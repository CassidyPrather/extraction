"""Furniture and street things, made the way a joiner, a cooper or a smith would.
Every one stands on y = 0, faces +z and takes (m, rng)."""
import math
import numpy as np
from scipy.interpolate import PchipInterpolator
from kit import *

IRONB, IRONL, BRASS, ROPE, INK = '#3d4246', '#5c6266', '#96703a', '#a08a62', '#2b2f33'
PINE, OAK, WALNUT, DRIFT, RUST, MUD = '#c79f6e', '#a9743f', '#4e3426', '#9a9082', '#74452c', '#9c8f73'
LAKE = 0.0                       # what stands lower than this has been under water; the boathouse hasn't
def wet(m): return m.point((0, 0, 0))[1] < LAKE
def own(rng): return np.random.default_rng(int(rng.integers(1 << 30)))          # a thing takes one number from the town's dice, so it can be remade without shuffling what comes after
def mix(a, b, t): a, b = (rgb(c) if isinstance(c, str) else np.asarray(c, float) for c in (a, b)); return a + (b - a) * t
TAU = 2 * math.pi
C, Sn = (lambda a: math.cos(a)), (lambda a: math.sin(a))


def tint(c, rng, lo=.86, hi=1.1): return np.asarray(rgb(c) if isinstance(c, str) else c) * rng.uniform(lo, hi)

def plank(m, size, color, pos, rng, bevel=.007, wob=.35, nails=(), solid=None, yaw=0, pitch=0, roll=0, kind=WOOD, face=2, tap=1.0):
    """A sawn board: never quite straight, edges rubbed. nails: (along, across) in halves, on axis `face`."""
    size = np.asarray(size, float); ax = int(size.argmax()); r = rng.normal(0, wob, 3)
    with m.at(pos, yaw + r[0], pitch + r[1], roll + r[2]):
        m.box(size, tint(color, rng), kind, bevel, solid=solid, fine=True, taper=tap)
        o = 3 - ax - abs(face) if ax != abs(face) else (ax + 1) % 3
        for a, b in nails:
            p = np.zeros(3); p[ax] = a * size[ax] / 2; p[o] = b * size[o] / 2; p[abs(face)] = size[abs(face)] / 2 * (1 if face >= 0 else -1)
            nail(m, p, abs(face), 1 if face >= 0 else -1)

def weather(m, j, by=.62, color='#8c7c69', end=None):
    """Bare timber drawn since piece j has stood outdoors, and then underwater, for years. Paint is left alone."""
    for i in range(j, len(m.P) if end is None else end):
        k = np.asarray(m.K[i]) == WOOD
        if k.any():
            C_ = m.C[i]; t = np.asarray(rgb(color)) * (.62 + .9 * C_.mean(-1, keepdims=True)); m.C[i] = np.where(k.reshape(-1, *[1] * (C_.ndim - 1)), C_ * (1 - by) + t * by, C_); m.K[i] = np.where(k, DEAD, m.K[i])
def local(m, i): R, t = m.stack[-1]; return (m.P[i] - t) @ R / (R[:, 0] @ R[:, 0])

def cleave(m, j, h, end=None):
    """Cut every piece since j along the level y = h, so what's under it can be another colour."""
    for i in range(j, len(m.P) if end is None else end):
        if not len(m.P[i]): continue
        d = local(m, i)[..., 1] - h; cut = (d.min(1) < -1e-4) & (d.max(1) > 1e-4)
        if not cut.any(): continue
        A = np.concatenate([m.P[i], m.N[i], m.C[i], m.S[i][..., None], m.G[i][..., None]], 2); K = np.asarray(m.K[i]); out, kk = [A[~cut]], [K[~cut]]
        for T, e, k in zip(A[cut], d[cut], K[cut]):
            for s in (1, -1):
                Q = []
                for a in range(3):
                    b = (a + 1) % 3
                    if e[a] * s >= 0: Q.append(T[a])
                    if e[a] * e[b] < 0: Q.append(T[a] + (T[b] - T[a]) * e[a] / (e[a] - e[b]))
                for q in range(1, len(Q) - 1): out.append(np.stack([Q[0], Q[q], Q[q + 1]])[None]); kk.append([k])
        A = np.concatenate(out); m.P[i], m.N[i], m.C[i], m.S[i], m.G[i], m.K[i] = A[..., :3], A[..., 3:6], A[..., 6:9], A[..., 9], A[..., 10], np.concatenate(kk)

def stood(m, j, h=.09, by=.62, color='#5d5443'):
    """How high the mud came on what has been drawn since piece j: dark and stained up to a line, a pale crust along it, never quite level."""
    n = len(m.P); hs = [h + .026 * (noise(q.mean((0, 1)) * 3.1) - .5) if len(q) else h for q in m.P[j:]]
    for i, a in zip(range(j, n), hs): cleave(m, i, a, i + 1); cleave(m, i, a + .010, i + 1)
    for i, a in zip(range(j, n), hs):
        if not len(m.P[i]): continue
        y = local(m, i)[..., 1].mean(1); c = m.C[i]; lo, line = (y < a)[:, None, None], ((y >= a) & (y < a + .010))[:, None, None]
        m.C[i] = np.where(lo, c * (1 - by) + rgb(color) * by * (.7 + .6 * noise(m.P[i] * 31)[..., None]), np.where(line, c * .62 + rgb('#b9ad90') * .38, c))

def silt(m, x0, z0, x1, z1, rng, h=.020, against='lb', n=16, cut=.42, c=MUD, y=0.0):
    """What the lake left on a board at y = 0: a drift, deepest against its walls (l, r, b, f), thinning to a ragged edge; or with none, a crust with its edges gone."""
    s = rng.uniform(0, 40, 3); W, D_ = x1 - x0, z1 - z0; L = min(W, D_); n = n * 2 if L > .15 else n
    def H(x, z):
        d = dict(l=x - x0, r=x1 - x, b=z - z0, f=z1 - z); a = sum(np.exp(-np.abs(d[k] / (L * .42)) ** 1.5) for k in against) / len(against) ** .7 if against else 1.05 - 1.5 * np.hypot((x - x0) / W - .5, (z - z0) / D_ - .5) ** 1.5
        a = a + (.46 if against else 1.5) * (fbm(np.stack([x * 3.4 / L, x * 0, z * 3.4 / L], -1) + s, 3) - .5) + .34 * (fbm(np.stack([x * 34, x * 0, z * 34], -1) + s, 3) - .5) * (L > .15) - cut          # the second: how it crumbles at the rim
        for k in 'lrbf':
            if k not in against: a = a - .9 * np.exp(-(d[k] / (L * .10)) ** 2)
        return h * np.where(a > 0, 1 - np.exp(-(np.maximum(a, 0) * 2.9) ** 1.7), np.maximum(a * 3, -.3))          # it thins to nothing, or it would lie there like a mat
    R_, t_ = m.stack[-1]; deep = lambda V: ((V - t_) @ R_ / (R_[:, 0] @ R_[:, 0]))[..., 1:2] - y          # at its edge it is the film the water left on everything
    m.grid(lambda u, v: (lambda x, z: np.stack([x, y + H(x, z), z], -1))(x0 + W * v, z0 + D_ * u), n, n, lambda V: mix(rgb('#a79a84'), rgb(c), np.clip(deep(V) / (h * .45), 0, 1)) * (.86 + .24 * np.clip(deep(V) / (h * .5), 0, 1) + .24 * (noise(V * 60 + s) - .5)[..., None]), PLAIN, sway=lambda u, v: 0 * u + 1.0, solid=False)          # `sway` tells the shader it's mud
    k = local(m, -1)[..., 1].max(1) > y + 2e-4
    for l in 'PNCKSG': getattr(m, l)[-1] = getattr(m, l)[-1][k]

def rust(m, x, y, z, L, w, rng, on=WOODL, c=RUST, kind=PLAIN):
    """A run of rust down a face that looks along +z, from iron at (x, y), fading into the colour it runs `on`. On a plastered wall it is plaster too, or the mud and the moss on that would stop at it."""
    k = 5; t = np.linspace(0, 1, k + 1); mid = x + np.r_[0, np.cumsum(rng.normal(0, w * .06, k))]; hw = w / 2 * np.interp(t, [0, .15, 1], [.55, 1, .16]) * rng.uniform(.8, 1.15, k + 1)
    V = np.stack([np.stack([mid + q * hw, y - t * L, 0 * t + z], -1) for q in (-1, -.3, .3, 1)]); on = rgb(on) if isinstance(on, str) else on; Q = np.stack([np.stack([mix(on, c, a * (1 - u) ** .7) for u in t]) for a in (0, .85, .85, 0)]); P, C_ = [], []
    for a in range(3):
        for b in range(k): e = ((a, b), (a, b + 1), (a + 1, b + 1), (a + 1, b)); P += [[V[e[i]] for i in q] for q in ((0, 1, 2), (0, 2, 3))]; C_ += [[Q[e[i]] for i in q] for q in ((0, 1, 2), (0, 2, 3))]
    m.tris(P, np.tile((0., 0., 1.), (len(P), 3, 1)), np.array(C_), kind, solid=False)

def hinge(m, L, w, rng, s=1, arm=(0, -.07), on=None, run=.24):
    """A strap hinge on a face at z = 0, reaching L towards s * x: a smith's, drawn out to a leaf, turned round the pin of a hook that is let into the wall `arm` away (x, z)."""
    r = own(rng); th = .0055; T = [(.004, w * .50), (L * .30, w * .44), (L * .74, w * .30), (L * .80, w * .24), (L * .86, w * .56), (L * .92, w * .50), (L, .0008)]; z1 = th; c = tint(IRONB, r, .85, 1.1); P, N, Q = [], [], []
    for (a, p), (b, q) in zip(T, T[1:]):
        for e in (((a, -p, z1), (b, -q, z1), (b, q, z1), (a, p, z1), (0, 0, 1)), ((a, p, 0), (b, q, 0), (b, q, z1), (a, p, z1), (0, 1, 0)), ((a, -p, 0), (b, -q, 0), (b, -q, z1), (a, -p, z1), (0, -1, 0))): v = [(s * x, y, z) for x, y, z in e[:4]]; P += [[v[0], v[1], v[2]], [v[0], v[2], v[3]]]; N += [[e[4]] * 3] * 2
    m.tris(P, N, c, METAL, solid=False)
    for x in (.14, .42, .70, .89): nail(m, (s * L * x, 0, z1), 2, 1, .0062, IRONB)
    m.tube([(0, -w * .62, .003), (0, w * .62, .003)], .0098, c, METAL, 10, solid=False); m.tube([(0, -w * .95, .003), (0, w * .80, .003)], .0058, IRONL, METAL, 8, solid=False); m.ball(.0072, IRONL, METAL, (0, w * .82, .003), .7, 8, 4, solid=False)
    d = np.array([s * arm[0], 0, arm[1]]); n = np.hypot(d[0], d[2]); y = -w * .92
    with m.at((d[0] / 2, y, .003 + d[2] / 2), yaw=math.degrees(math.atan2(d[0], d[2]))): m.box((.013, .012, n + .018), c, METAL, .003, solid=False)
    if on is not None and wet(m):
        for x, k in ((.14, 1), (.42, .7), (.89, .8)): rust(m, s * L * x + r.normal(0, .003), -w * .30, .0008, min(r.uniform(.07, .16) * k, run), r.uniform(.010, .017), r, on, '#8a4f2a')
        rust(m, s * .012, -w * .5, .0008, min(r.uniform(.12, .24), run), .018, r, on, '#8a4f2a')

def rusty(m, j, by=.7, scale=26, low=None):
    """Iron drawn since piece j, gone to rust in blooms. low: a height it is rustier below."""
    for i in range(j, len(m.P)):
        k = (np.asarray(m.K[i]) == METAL) & (m.C[i][:, 0, 0] - m.C[i][:, 0, 2] < .08)          # brass doesn't
        if not k.any(): continue
        q = np.clip((noise(m.P[i] * scale) - .5) * 3 + by + (0 if low is None else .6 * np.clip(1 - local(m, i)[..., 1] / low, -1, 1)), 0, .95)[..., None]; r = rgb(RUST) * (.55 + .9 * noise(m.P[i] * scale * 2.7 + 9))[..., None]
        m.C[i] = np.where(k[:, None, None], m.C[i] * (1 - q) + r * q, m.C[i])

def knots(m, pts, color, y=0.0):
    """Knots in the face of a pine board, looking up +y."""
    a = np.linspace(0, TAU, 10)
    for x, z, s in pts:
        c = np.asarray(rgb(color)); q = np.stack([np.cos(a) * s * 1.35, a * 0, np.sin(a) * s], 1) + (x, y, z); P, C_ = [], []
        for i in range(9):
            o = np.array([x, y, z]); A, B = o + (q[i] - o) * .55, o + (q[i + 1] - o) * .55; P += [[o, B, A], [A, B, q[i + 1]], [A, q[i + 1], q[i]]]; k0, k1, k2 = c * (.16, .13, .11), c * (.34, .27, .22), c * (.80, .74, .68); C_ += [[k0, k1, k1], [k1, k1, k2], [k1, k2, k2]]
        m.tris(P, np.tile((0., 1., 0.), (len(P), 3, 1)), np.array(C_), PLAIN, solid=False)

def nail(m, p, ax=2, s=1, r=.007, color=IRONB, kind=METAL):
    rt = dict(pitch=90 * s) if ax == 2 else dict(roll=-90 * s) if ax == 0 else dict(pitch=0 if s > 0 else 180)
    with m.at(p, **rt): m.lathe([(r, -.001), (r * .8, .003), (0, .004)], color, kind, 6, solid=False)

def turned(m, prof, color, seg=12, kind=WOOD, solid=None, crease=48): m.lathe(prof, color, kind, seg, solid=solid, crease=crease)

def curve(pts, n=6):
    """A smooth line through the points."""
    X = np.asarray(pts, float); X = np.vstack([2 * X[0] - X[1], X, 2 * X[-1] - X[-2]]); out = []
    for i in range(1, len(X) - 2):
        a, b, c, d = X[i - 1:i + 3]
        for t in np.arange(n) / n: out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.vstack(out + [X[-2]])

def rod(m, pts, r, color=IRONB, kind=METAL, seg=6, n=6, solid=False, **k): m.tube(curve(pts, n) if len(pts) > 2 else pts, r, color, kind, seg, solid=solid, **k)

def strap(m, pts, w, side, color, t=.0035, kind=CLOTH, n=6, solid=False):
    """A flat strip, w across along `side` and t thick, bent through the points: leather, hoop iron, a spoon's handle. w: one number, or one a point."""
    p = np.asarray(curve(pts, n) if len(pts) > 2 else pts, float); k = len(p) - 1; W = (np.full(k + 1, w) if np.ndim(w) == 0 else np.interp(np.linspace(0, len(pts) - 1, k + 1), range(len(pts)), w))[:, None]; sd = norm(np.asarray(side, float)); T = norm(np.gradient(p, axis=0)); nn = norm(np.cross(T, sd)); ring = [(-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1)]; R = np.stack([p + sd * W / 2 * a + nn * t / 2 * b for a, b in ring]); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; P, N, S, G = [], [], [], []
    for i in range(4):
        q = (R[i] + R[i + 1]) / 2 - p; q = norm(q)
        for j in range(k): e = ((i, j), (i + 1, j), (i + 1, j + 1), (i, j + 1)); P += [[R[e[h]] for h in o] for o in ((0, 1, 2), (0, 2, 3))]; N += [[q[e[h][1]] for h in o] for o in ((0, 1, 2), (0, 2, 3))]; S += [[L[e[h][1]] for h in o] for o in ((0, 1, 2), (0, 2, 3))]; G += [[ring[e[h][0]][0] * w_ for h, w_ in zip(o, [W.max() / 2] * 3)] for o in ((0, 1, 2), (0, 2, 3))]
    for j, s in ((0, -1), (k, 1)): P += [[R[h][j] for h in o] for o in ((0, 1, 2), (0, 2, 3))]; N += [[T[j] * s] * 3] * 2; S += [[0] * 3] * 2; G += [[0] * 3] * 2
    P = np.array(P); m.tris(P, N, color(P) if callable(color) else color, kind, solid=solid, grain=(np.array(S), np.array(G)) if kind in GRAINED else None)

def stroke(m, pts, w, z, c, n=5, wob=0.0):
    """A line drawn with chalk, a brush or a knife on the plane z, facing +z: w wide, thin where the hand came and went."""
    p = np.asarray(curve([(*q, 0) for q in pts], n) if len(pts) > 2 else [(*q, 0) for q in pts], float)[:, :2]
    if len(p) == 2: p = p[0] + (p[1] - p[0]) * np.linspace(0, 1, max(3, 1 + int(np.hypot(*(p[1] - p[0])) / (w * 9))))[:, None]
    if wob: p = p + wob * (noise(np.column_stack([p * 41, p[:, 0] * 0])) - .5)[:, None]
    d = norm(np.gradient(p, axis=0)); s = np.column_stack([-d[:, 1], d[:, 0]]); hw = w / 2 * (.80 + .45 * noise(np.column_stack([p / w * .7, p[:, 0] * 0]))) * np.interp(np.arange(len(p)), [0, .6, len(p) - 1.6, len(p) - 1], [.55, 1, 1, .45]); A, B = p + s * hw[:, None], p - s * hw[:, None]
    P = np.concatenate([np.stack([A[:-1], B[:-1], B[1:]], 1), np.stack([A[:-1], B[1:], A[1:]], 1)]); P = np.concatenate([P, np.full((*P.shape[:2], 1), z)], -1); m.tris(P, np.tile((0., 0., 1.), (len(P), 3, 1)), c(P) if callable(c) else c, PLAIN, solid=False)

def blot(m, x, y, r, z, c, rng, n=16, drops=5, rag=.24):
    """A spill that has dried, on the plane z: ragged, darker at its edge, and what flew off it."""
    c = np.asarray(rgb(c) if isinstance(c, str) else c)
    for k in range(drops + 1):
        if k: a, d, q = rng.uniform(0, TAU), rng.uniform(1.2, 2.1) * r, r * rng.uniform(.07, .20); o = (x + d * C(a), y + d * Sn(a)); j = 7
        else: o, q, j = (x, y), r, n
        a = np.arange(j + 1) * TAU / j; R = q * (1 + (rag if k == 0 else .1) * np.r_[(e := rng.uniform(-1, 1, j)), e[:1]]); p = np.stack([o[0] + R * np.cos(a), o[1] + R * np.sin(a), a * 0 + z], 1); i = p * .74 + np.array([*o, z]) * .26; P, C_ = [], []
        for h in range(j): P += [[(*o, z), i[h], i[h + 1]], [i[h], p[h], p[h + 1]], [i[h], p[h + 1], i[h + 1]]]; C_ += [[c * 1.35, c * 1.15, c * 1.15], [c * 1.15, c * .8, c * .8], [c * 1.15, c * .8, c * 1.15]]
        m.tris(P, np.tile((0., 0., 1.), (len(P), 3, 1)), np.array(C_), PLAIN, solid=False)

def finer(T, where):
    """Each of the triangles T with a corner in `where` cut in four."""
    k = where(T).any(1); a, b, c = T[k].transpose(1, 0, 2); q = np.linalg.norm(a, axis=1, keepdims=True); d, e, f = (norm(x + y) * q for x, y in ((a, b), (b, c), (c, a))); return np.concatenate([T[~k], *(np.stack(t, 1) for t in ((a, d, f), (d, b, e), (f, e, c), (d, e, f)))])

def holed(m, outline, at, hx, hy, put, color, kind=WOOD, up=False):
    """A board with a hand hole through it, in one piece, its grain along x (up: along y). outline: its corners, anticlockwise; the hole: its middle and half sizes, with round ends; put(x, y, side) says where that is."""
    E = np.asarray(outline, float) - at; F = np.roll(E, -1, 0); cn = np.arctan2(E[:, 1], E[:, 0]); a = np.unique(np.round(np.r_[np.linspace(-math.pi, math.pi, 49)[:-1], cn], 6)); D = np.stack([np.cos(a), np.sin(a)], 1)
    den = D[:, None, 0] * (F - E)[None, :, 1] - D[:, None, 1] * (F - E)[None, :, 0]; den = np.where(np.abs(den) < 1e-12, 1e-12, den); t = (E[None, :, 0] * (F - E)[None, :, 1] - E[None, :, 1] * (F - E)[None, :, 0]) / den; q = (E[None, :, 0] * D[:, None, 1] - E[None, :, 1] * D[:, None, 0]) / den; t = np.where((q > -1e-6) & (q < 1 + 1e-6) & (t > 0), t, np.inf)
    B = D * t.min(1)[:, None]; side = t.argmin(1); L = hx - hy; h = np.minimum(np.where(np.abs(D[:, 1]) > 1e-9, hy / np.maximum(np.abs(D[:, 1]), 1e-9), 9), 9); x_ = np.abs(D[:, 0]) * h; dx = np.abs(D[:, 0]); h = np.where(x_ > L, L * dx + np.sqrt(np.maximum(hy ** 2 - (L * D[:, 1]) ** 2, 0)), h); A = D * h[:, None]
    n = len(a); j = (np.arange(n) + 1) % n; w = lambda p, s: np.stack(np.broadcast_arrays(*put(p[:, 0] + at[0], p[:, 1] + at[1], s)), -1); M = A + (B - A) * np.minimum(.004 / np.maximum(np.linalg.norm(B - A, axis=1), .004), 1)[:, None]; c = rgb(color) if isinstance(color, str) else np.asarray(color); P, N, C_, g = [], [], [], []
    def quads(p0, p1, q1, q0, n0, n1, m1, m0, k0, k1, e0, e1, f1, f0):
        for t in ((0, 1, 2), (0, 2, 3)): P.append(np.stack([(p0, p1, q1, q0)[i] for i in t], 1)); N.append(np.stack([(n0, n1, m1, m0)[i] for i in t], 1)); C_.append(np.stack([np.tile(c * (k0, k0, k1, k1)[i], (n, 1)) for i in t], 1)); g.append(np.stack([(e0, e1, f1, f0)[i] for i in t], 1))
    for s in (-1, 1):
        for U, V, k0, k1 in ((A, M, 1.16, 1.0), (M, B, 1.0, 1.0)): u, v = w(U, s), w(V, s); nu, nv = norm(u - w(U, -s)), norm(v - w(V, -s)); quads(u, u[j], v[j], v, nu, nu[j], nv[j], nv, k0, k1, U, U[j], V[j], V)
    u, v = w(A, 1), w(A, -1); nn = norm(w(A - D * 1e-4, 0) - w(A, 0)); quads(u, u[j], v[j], v, nn, nn[j], nn[j], nn, 1.05, 1.05, A, A[j], A[j], A)
    en = np.stack([(F - E)[:, 1], -(F - E)[:, 0]], 1); en = en / np.maximum(np.linalg.norm(en, axis=1, keepdims=True), 1e-9); m2 = (B + B[j]) / 2; ei = np.array([np.argmin(np.abs(((p - E) * en).sum(1))) for p in m2]); nn = norm(w(m2 + en[ei] * 1e-4, 0) - w(m2, 0)); u, v = w(B, 1), w(B, -1); quads(u, u[j], v[j], v, nn, nn, nn, nn, .96, .96, B, B[j], B[j], B)
    g = np.concatenate(g); m.tris(np.concatenate(P), np.concatenate(N), np.concatenate(C_), kind, solid=False, grain=(g[..., 1], g[..., 0]) if up else (g[..., 0], g[..., 1]))

def carve(T, f):
    """Triangles T cut along f = 0. f: their corners -> a number each."""
    d = f(T); cut = (d.min(1) < -1e-9) & (d.max(1) > 1e-9); out = [T[~cut]]
    for t, e in zip(T[cut], d[cut]):
        for s in (1, -1):
            Q = []
            for a in range(3):
                b = (a + 1) % 3
                if e[a] * s >= 0: Q.append(t[a])
                if e[a] * e[b] < 0: Q.append(t[a] + (t[b] - t[a]) * e[a] / (e[a] - e[b]))
            if len(Q) > 2: out.append(np.array([[Q[0], Q[q], Q[q + 1]] for q in range(1, len(Q) - 1)]))
    return np.concatenate(out)

def beam(m, a, b, w, h, color=WOODC, rng=None, bevel=.007, over=0.0, kind=WOOD, solid=False):
    """A squared timber from a to b: w across, h deep."""
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = np.linalg.norm(d)
    with m.at((a + b) / 2, yaw=math.degrees(math.atan2(d[0], d[2])), pitch=-math.degrees(math.asin(d[1] / L))): m.box((w, h, L + over), tint(color, rng) if rng is not None else color, kind, bevel, solid=solid, fine=True)

def loop(r, n=17, plane='xz', c=(0, 0, 0), a0=0, a1=360):
    a = np.radians(np.linspace(a0, a1, n)); z = a * 0
    return np.stack(dict(xz=(r * np.cos(a), z, r * np.sin(a)), xy=(r * np.cos(a), r * np.sin(a), z), yz=(z, r * np.cos(a), r * np.sin(a)))[plane], -1) + c

def band(m, f, y0, y1, color=IRONB, seg=24, th=.006, lap=0.0, solid=False):
    """A flat iron hoop that hugs a round thing; f(y) is its radius there."""
    m.lathe([(f(y0) - .004, y0), (f(y0) + th, y0 + .002), (f(y1) + th, y1 - .002), (f(y1) - .004, y1)], color, METAL, seg, solid=solid)
    ym = (y0 + y1) / 2; h = (y1 - y0) / 2                      # where its ends lap, and the two rivets
    for da in (-.05, .05):
        with m.at((0, ym, 0), yaw=math.degrees(lap + da)):
            with m.at((0, 0, f(ym) + th)): nail(m, (0, 0, 0), 2, 1, .009)

def ropecoil(m, r, turns, t, rng, color=ROPE, solid=False):
    a = np.linspace(0, TAU * turns, int(turns * 26)); w = np.interp(a, np.linspace(0, TAU * turns, int(turns * 9)), rng.normal(0, .006, int(turns * 9)))
    lay = np.floor(a / TAU) % 3; m.tube(np.stack([(r - lay * t * .9 + w) * np.cos(a), t + a / TAU * t * .62 + w * .4, (r - lay * t * .9 + w) * np.sin(a)], 1), t, color, LAID, 9, solid=solid)


# ---- the cooper ----
def barrel(m, rng, lid=None, h=.92, foot=False):
    j0 = len(m.P)
    lid = rng.random() < .72 if lid is None else lid
    R = lambda y: .262 + .078 * (1 - ((np.asarray(y) / h - .5) * 2) ** 2) ** .9
    n = 18; edge = np.cumsum(rng.uniform(.82, 1.18, n)); edge = np.r_[0, edge] / edge[-1] * TAU
    base = str(rng.choice(['#7a5636', '#6d4e33', '#83603f']))
    for i in range(n):
        a0, a1 = edge[i], edge[i + 1]; top = h + rng.uniform(-.006, .003); c = tint(base, rng, .78, 1.16)
        def f(u, v, a0=a0, a1=a1, top=top):                        # across u, up v; long edges eased so each stave reads
            e = np.interp(u, [0, 1 / 3, 2 / 3, 1], [.0012, .10, .90, .9988]); a = a0 + (a1 - a0) * e; y = v * top
            r = R(np.clip(y, 0, h)) - np.where((u < .1) | (u > .9), .0065, 0); return np.stack([r * np.cos(a), y, r * np.sin(a)], -1)
        stain = lambda V, c=c: c * (1 - .30 * np.exp(-((V[..., 1:2] - .06) / .10) ** 2)) * (1 - .22 * np.exp(-((V[..., 1:2] - h + .03) / .07) ** 2))
        m.grid(f, 3, 9, stain, WOOD, solid=False); face_out(m)
    m.lathe([(R(y) - .017, y) for y in np.r_[np.linspace(.01, h - .03, 7), h - .020]], '#1d140d', WOOD, 24, solid=False)          # dark behind the seams
    m.lathe([(R(h) - .004, h - .002), (R(h) - .034, h - .012), (R(h) - .040, h - .06)] + ([] if lid else [(float(R(y)) - .036, y) for y in (.7, .5, .3)]), WOODD, WOOD, 24, solid=False, flip=False)
    m.lathe([(R(0), .0), (R(.2), .2), (R(.45), .45), (R(.7), .7), (R(h), h)], WOODC, WOOD, 10); drop(m)     # what you bump into
    ri = R(h) - .038
    if foot:                                                 # lying down, it shows what it stood on: a head as at the top, set in a hand's breadth of stave
        r_, g_, ys = float(R(0)) - .012, np.random.default_rng(7), .045
        m.lathe([(r_ - .012, ys + .002), (r_, .004)], WOODD, WOOD, 24, solid=False, flip=False); inward(m)
        for i in range(5):
            x0, x1 = -r_ + i * 2 * r_ / 5 + .002, -r_ + (i + 1) * 2 * r_ / 5 - .002; q = np.linspace(x0, x1, 5); z = np.sqrt(np.maximum(r_ ** 2 - q ** 2, 0)); c = tint(base, g_, .80, 1.08)
            for j in range(4):
                for s_, y_ in ((-1, ys), (1, ys + .018)): m.quad((q[j], y_, z[j]), (q[j + 1], y_, z[j + 1]), (q[j + 1], y_, -z[j + 1]), (q[j], y_, -z[j]), c, WOOD, (0, s_, 0), solid=False)
    if lid:
        y = h - .05; k = 5
        for i in range(k):                                    # the head, in five boards
            x0, x1 = -ri + i * 2 * ri / k + .002, -ri + (i + 1) * 2 * ri / k - .002; q = np.linspace(x0, x1, 5); z = np.sqrt(np.maximum(ri ** 2 - q ** 2, 0)); c = tint(base, rng, .85, 1.12)
            for j in range(4): m.quad((q[j], y, z[j]), (q[j + 1], y, z[j + 1]), (q[j + 1], y, -z[j + 1]), (q[j], y, -z[j]), c, WOOD, (0, 1, 0), solid=False)
        m.lathe([(ri + .004, y - .004), (0, y - .004)], '#1d140d', WOOD, 18, solid=False, flip=False); m.N[-1] = np.abs(m.N[-1])
        turned(m, [(.030, y), (.030, y + .012), (.024, y + .018), (0, y + .018)], WOODL, 10, solid=False)
        m.lathe([(ri + .01, y), (0, y)], WOODC, WOOD, 12, flip=False); drop(m)
    else: m.lathe([(R(h * .72) - .012, h * .72), (0, h * .72)], '#22302c', GLASS, 20, solid=False)
    la = rng.uniform(0, TAU)
    for y0, y1 in ((.012, .058), (.135, .172), (.285, .322), (h - .322, h - .285), (h - .172, h - .135), (h - .062, h - .016)): band(m, R, y0, y1, IRONB if rng.random() < .8 else '#5a4438', 26, lap=la + rng.normal(0, .2))
    with m.at((0, h * .5, 0), yaw=90 - math.degrees((lambda i: edge[i] + edge[i + 1])(int(np.argmax(np.diff(edge)))) / 2)):            # the bung, in the widest stave
        with m.at((0, 0, R(h * .5) - .002), pitch=90): turned(m, [(.032, 0), (.032, .006), (.022, .007), (.02, .02), (0, .021)], WOODL, 9, solid=False)
    if wet(m):
        g = np.random.default_rng(int(la * 1e6)); rusty(m, j0, -.05, 14); stood(m, j0, g.uniform(.08, .14))
        for a in g.uniform(0, TAU, 9): y = g.choice([h - .172, h - .322, .285, h - .062]); rust(m, 0, y, .0022, g.uniform(.08, .13), g.uniform(.012, .022), g, base, '#4a2a18'); onto(m, R, a)
        if lid: silt(m, -.20, -.20, .20, .20, g, .016, '', 14, .18, y=h - .050)

def face_out(m, i=-1):
    """Point the normals of the last piece away from the y axis."""
    R, t = m.stack[-1]; q = (m.P[i] - t) @ R; q[..., 1] = 0; s = np.sign((m.N[i] @ R * q).sum(-1).mean()) or 1; m.N[i] = m.N[i] * s

def drop(m, low=0.0):
    """Keep the last piece to bump into and to cast a shadow, but don't draw it. `low`: how far under what is drawn its shadow begins, or it would fall on that too."""
    m.P[-1] = m.P[-1] - (0, low, 0)
    m.proxy.append((len(m.P) - 1, [getattr(m, k).pop() for k in 'PNCKSG']))


def arch(m, cx, y0, rx, ry, n, t, z0, z1, color, key=None, rng=None, b=.018, lap=.012):
    """Wedge stones cut to a curved head, half as wide as rx and rising ry from y0. They hang `lap` into the opening, so the wall's own edge never shows. key: colour of the keystone."""
    for i in range(n):
        top = key is not None and i == n // 2; t_, z, c = (t * 1.22, z1 + .022, key) if top else (t, z1, color); k = 4; g = .0045
        a0, a1 = math.pi * (1 - i / n), math.pi * (1 - (i + 1) / n); c = tint(c, rng, .90, 1.07) if rng is not None else c
        def loop(d):                                           # its outline, d in from the edge
            q = np.linspace(a0, a1, k + 1); I = np.column_stack([cx + (rx - lap + d) * np.cos(q), y0 + (ry - lap + d) * np.sin(q)]); O = np.column_stack([cx + (rx + t_ - d) * np.cos(q), y0 + (ry + t_ - d) * np.sin(q)])
            for A, at, s in ((0, q[0], -1), (-1, q[-1], 1)): v = np.array([-math.sin(at), math.cos(at)]) * s * (g + d); I[A] += v; O[A] += v
            return I, O
        (I, O), (i_, o_) = loop(0), loop(b); L, l = np.concatenate([I, O[::-1]]), np.concatenate([i_, o_[::-1]]); on = lambda p, z: np.column_stack([p, np.full(len(p), z)]); r = lambda q: np.roll(q, -1, 0); N = np.tile((0., 0., 1.), (len(L), 1))
        e = r(L) - L; side = norm(np.column_stack([e[:, 1], -e[:, 0], np.zeros(len(L))]))
        P = [np.stack([on(i_[:-1], z), on(i_[1:], z), on(o_[1:], z)], 1), np.stack([on(i_[:-1], z), on(o_[1:], z), on(o_[:-1], z)], 1)]; M = [np.tile((0., 0., 1.), (k, 3, 1))] * 2
        for (A, za, B, zb, na, nb) in ((l, z, L, z - b, N, norm(side + N * .5)), (L, z - b, L, z0, norm(side + N * .5), side)):
            a, b_, c_, d_ = on(A, za), on(B, zb), on(r(B), zb), on(r(A), za); P += [np.stack([a, b_, c_], 1), np.stack([a, c_, d_], 1)]; M += [np.stack([na, nb, nb], 1), np.stack([na, nb, na], 1)]
        P += [np.stack([on(I[1:], z0), on(I[:-1], z0), on(O[1:], z0)], 1), np.stack([on(O[1:], z0), on(I[:-1], z0), on(O[:-1], z0)], 1)]; M += [np.tile((0., 0., -1.), (k, 3, 1))] * 2          # and a back: where the wall behind stands further off you see them from within
        m.tris(np.concatenate(P), np.concatenate(M), c, STONE, solid=False)
    for i in range(n + 1):                                    # mortar in the joints, or daylight comes through where they hang into the opening
        q = math.pi * (1 - i / n); a, o = (np.array([cx + (rx + d) * math.cos(q), y0 + (ry + d) * math.sin(q)]) for d in (.007 - lap, t - .014)); e = o - a; mid = (a + o) / 2
        with m.at((*mid, (z0 + z1) / 2), roll=math.degrees(math.atan2(e[1], e[0]))): m.box((float(np.hypot(*e)), .0125, z1 - z0 - .024), '#7d705c', STONE, 0, solid=False)


def within(E, x0, y0, x1, y1):
    """What of outline E lies in a box."""
    Q = [tuple(p) for p in E]
    for ax, at, s in ((0, x0, 1), (0, x1, -1), (1, y0, 1), (1, y1, -1)):
        R = []
        for p, q in zip(Q, Q[1:] + Q[:1]):
            a, b = (p[ax] - at) * s, (q[ax] - at) * s
            if a >= 0: R.append(p)
            if a * b < 0: t = a / (a - b); R.append((p[0] + (q[0] - p[0]) * t, p[1] + (q[1] - p[1]) * t))
        Q = R
        if len(Q) < 3: return []
    return [p for k, p in enumerate(Q) if math.dist(p, Q[k - 1]) > .002]


def ears(Q):
    """Triangles of an outline that goes round anticlockwise."""
    Q, out = list(Q), []; turn = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    while len(Q) > 3:
        for k in range(len(Q)):
            a, b, c = Q[k - 1], Q[k], Q[(k + 1) % len(Q)]
            if turn(a, b, c) > 0 and not any(p not in (a, b, c) and turn(a, b, p) >= 0 and turn(b, c, p) >= 0 and turn(c, a, p) >= 0 for p in Q): break
        else: k = 0
        out.append((Q[k - 1], Q[k], Q[(k + 1) % len(Q)])); Q.pop(k)
    return out + [tuple(Q)] if len(Q) == 3 else out


def fallen(m, wall, rng, a=.5, b=.3, rubble=False):
    """Where plaster has come away: a swollen, broken lip, a ledge of the rough coat that was under it, then bare brick, or rubble stone. Cracks run on into the wall. In the xy plane, facing +z."""
    first = len(m.P)
    n = 46; t = np.arange(n) * TAU / n + rng.normal(0, .025, n); wall = rgb(wall) if isinstance(wall, str) else np.asarray(wall); wave = lambda k, s: s * np.sin(t * k + rng.uniform(0, TAU))
    f = 1 + wave(2, .15) + wave(3, .13) + wave(5, .09) + wave(9, .05) + rng.normal(0, .035, n)
    E = np.stack([a * f * np.cos(t), b * f * np.sin(t)], 1); g = np.clip(.80 + wave(2, .11) + wave(5, .08) + wave(11, .03) + rng.normal(0, .02, n), .55, .965); F = E * g[:, None]
    O = E * (1 + .11 / np.linalg.norm(E, axis=1, keepdims=True)); on = lambda p, z: np.column_stack([p, np.full(len(p), z)]); roll = lambda q: np.roll(q, -1, 0)
    face = lambda ring: norm(np.column_stack([(d := roll(ring) - ring)[:, 1], -d[:, 0], np.zeros(n)]))
    def band(p, zp, q, zq, N, M, c, kind):                     # between two outlines, p nearer the middle
        A, B, C, D = on(p, zp), on(q, zq), on(roll(q), zq), on(roll(p), zp)
        m.tris(np.concatenate([np.stack([A, B, C], 1), np.stack([A, C, D], 1)]), np.concatenate([np.stack([N, M, roll(M)], 1), np.stack([N, roll(M), roll(N)], 1)]), c, kind, solid=False)
    z = np.tile((0., 0., 1.), (n, 1)); lip = norm(np.column_stack([E * .5 / np.linalg.norm(E, axis=1, keepdims=True), np.ones(n)])); coat = wall * .35 + rgb('#a08d75') * .5
    band(E, .036, O, -.006, lip, z, wall, PLASTER); band(E, .024, E, .036, -face(E), -face(E), wall * .86, PLASTER)
    band(F, .027, E, .024, z, z, coat, STONE); band(F, .012, F, .027, -face(F), -face(F), coat * .8, STONE)
    m.tris(np.stack([on(F * 0, .012), on(F, .012), on(roll(F), .012)], 1), z[:, None].repeat(3, 1), '#8d7e6a', STONE, solid=False)          # mortar
    H, L = (.175, .33) if rubble else (.083, .245); tones = ("#c2b091", "#a3967f", "#b59f7c", "#93866f") if rubble else ('#a8634a', '#b06a4c', '#98553f', '#b57a58')
    for i in range(int(np.floor(F[:, 1].min() / H)), int(np.ceil(F[:, 1].max() / H))):
        for j in range(int(np.floor(F[:, 0].min() / L)) - 1, int(np.ceil(F[:, 0].max() / L)) + 1):
            x = (j + (i % 2) * .5) * L; Q = within(F, x + .005, i * H + .003, x + L - .005, (i + 1) * H - .009)
            if len(Q) < 3 or rng.random() < .05 or np.ptp(np.array(Q), 0).min() < .012: continue
            c, y = tint(rng.choice(tones), rng, .82, 1.1), .012 + rng.uniform(.004, .011); T = ears(Q); m.tris([[(*p, y) for p in q] for q in T], np.tile((0., 0., 1.), (len(T), 3, 1)), c, STONE, solid=False)
            P, N = [], []
            for p, q in zip(Q, Q[1:] + Q[:1]): P += [[(*p, y), (*p, .012), (*q, .012)], [(*p, y), (*q, .012), (*q, y)]]; N += [[norm(np.array([q[1] - p[1], p[0] - q[0], 0.]))] * 3] * 2
            m.tris(P, N, c * .85, STONE, solid=False)
    for k in rng.choice(n, 3, replace=False):                  # cracks
        p, zp = E[k], .037; d = norm(E[k]); w = .006; P = []
        for _ in range(int(rng.integers(4, 8))):
            q = p + d * (.13 if zp > .03 else rng.uniform(.035, .075)); s_ = np.array([-d[1], d[0]]); v = w * .75; A, B, C, D = (*(p - s_ * w / 2), zp), (*(q - s_ * v / 2), .004), (*(q + s_ * v / 2), .004), (*(p + s_ * w / 2), zp)
            P += [[A, B, C], [A, C, D]]; p, w, zp = q, v, .004; d = norm(d + rng.normal(0, .55, 2))
        m.tris(P, np.tile((0., 0., 1.), (len(P), 3, 1)), wall * .42, PLASTER, solid=False)
    m.shadeless = getattr(m, 'shadeless', set()) | set(range(first, len(m.P)))          # too shallow to throw a shadow, but made plainer it would throw a false one


def capital(ch):
    """A signwriter's capital, one high: its strokes down their middles, and how wide it is."""
    bow = lambda x, y, xr, top, bot, k=11: [(x, top), *[(xr - .15 + .15 * math.copysign(abs(math.sin(a)) ** .75, math.sin(a)), (top + bot) / 2 + (top - bot) / 2 * math.copysign(abs(math.cos(a)) ** .75, math.cos(a))) for a in np.linspace(0, math.pi, k)], (x, bot)]
    egg = lambda a0, a1, k=30: [(.27 + .195 * math.copysign(abs(math.cos(a)) ** .72, math.cos(a)), .5 + .445 * math.copysign(abs(math.sin(a)) ** .72, math.sin(a))) for a in np.linspace(math.radians(a0), math.radians(a1), k)]
    stem = lambda x: [(x, -.1), (x, 1.1)]; bar = lambda y, a=.075, b=.47: [(a, y), (b, y)]
    return {'A': ([[(.055, -.1), (.30, 1.06)], [(.545, -.1), (.30, 1.06)], bar(.27, .16, .44)], .60), 'B': ([stem(.075), bow(.075, 0, .43, .945, .53), bow(.075, 0, .47, .53, .055)], .54), 'C': ([egg(38, 322)], .53), 'D': ([stem(.075), bow(.075, 0, .47, .945, .055)], .54),
            'E': ([stem(.075), bar(.945, b=.45), bar(.51, b=.40), bar(.055, b=.46)], .47), 'F': ([stem(.075), bar(.945, b=.45), bar(.49, b=.39)], .46), 'G': ([egg(38, 360), [(.465, .5), (.465, -.0)], bar(.46, .30, .53)], .56), 'H': ([stem(.075), stem(.475), bar(.51)], .55), 'I': ([stem(.075)], .15), 'K': ([stem(.075), [(.08, .36), (.52, 1.08)], [(.22, .56), (.54, -.1)]], .55),
            'L': ([stem(.075), bar(.055, b=.44)], .45), 'M': ([stem(.075), stem(.655), [(.075, 1.08), (.365, .22)], [(.655, 1.08), (.365, .22)]], .73), 'N': ([stem(.075), stem(.485), [(.06, 1.1), (.50, -.1)]], .56), 'O': ([egg(0, 360)], .54), 'P': ([stem(.075), bow(.075, 0, .47, .945, .45)], .53), 'R': ([stem(.075), bow(.075, 0, .46, .945, .49), [(.27, .49), (.50, -.1)]], .54),
            'S': ([[(.27 + .19 * x, y) for x, y in curve([(.95, .74, 0), (.72, .91, 0), (0, .945, 0), (-.85, .87, 0), (-.95, .70, 0), (-.55, .56, 0), (.45, .45, 0), (.98, .30, 0), (.85, .12, 0), (0, .055, 0), (-.75, .09, 0), (-.98, .27, 0)], 4)[:, :2]]], .53), 'T': ([bar(.945, 0, .50), stem(.25)], .50), 'U': ([[(.075, 1.1), (.075, .35), (.09, .17), (.16, .08), (.27, .055), (.38, .08), (.45, .17), (.465, .35), (.465, 1.1)]], .54),
            'V': ([[(.05, 1.1), (.29, -.04)], [(.53, 1.1), (.29, -.04)]], .58), 'Y': ([[(.04, 1.1), (.28, .44)], [(.52, 1.1), (.28, .44)], [(.28, .52), (.28, -.1)]], .56), ',': ([[(.09, .10), (.03, -.10)]], .13), '.': ([[(.07, -.02), (.07, .13)]], .14), '&': ([[(.55, .02), (.16, .70), (.17, .90), (.28, .955), (.38, .88), (.36, .70), (.10, .42), (.06, .20), (.18, .06), (.34, .08), (.50, .42)]], .56),
            'Q': ([egg(0, 360), [(.30, .26), (.52, -.10)]], .54), '0': ([[tuple(q) for q in curve([(0.24, 0.945, 0), (0.1, 0.84, 0), (0.065, 0.5, 0), (0.1, 0.16, 0), (0.24, 0.055, 0), (0.38, 0.16, 0), (0.415, 0.5, 0), (0.38, 0.84, 0), (0.24, 0.945, 0)], 4)[:, :2]]], 0.48),
            '1': ([[(.06, .74), (.21, .93)], [(.21, 1.1), (.21, -.1)]], 0.3),
            '2': ([[tuple(q) for q in curve([(0.07, 0.72, 0), (0.13, 0.89, 0), (0.26, 0.945, 0), (0.39, 0.87, 0), (0.42, 0.7, 0), (0.32, 0.46, 0), (0.17, 0.26, 0), (0.07, 0.055, 0)], 4)[:, :2]], [(.05, .055), (.46, .055)]], 0.48),
            '3': ([[tuple(q) for q in curve([(0.07, 0.80, 0), (0.15, 0.91, 0), (0.26, 0.945, 0), (0.39, 0.86, 0), (0.39, 0.64, 0), (0.22, 0.53, 0), (0.41, 0.40, 0), (0.42, 0.18, 0), (0.25, 0.055, 0), (0.12, 0.09, 0), (0.05, 0.22, 0)], 4)[:, :2]]], 0.48),
            '5': ([[(.42, .945), (.11, .945)], [(.12, .98), (.09, .50)], [tuple(q) for q in curve([(0.09, 0.53, 0), (0.24, 0.60, 0), (0.39, 0.50, 0), (0.42, 0.28, 0), (0.33, 0.10, 0), (0.19, 0.055, 0), (0.05, 0.17, 0)], 4)[:, :2]]], 0.48),
            '6': ([[tuple((.48 - x, 1 - y)) for x, y in curve([(0.4, 0.66, 0), (0.29, 0.5, 0), (0.13, 0.52, 0), (0.065, 0.7, 0), (0.12, 0.88, 0), (0.25, 0.945, 0), (0.38, 0.86, 0), (0.415, 0.62, 0), (0.36, 0.26, 0), (0.24, 0.055, 0)], 4)[:, :2]]], 0.48),
            '4': ([[(.34, 1.06), (.03, .30)], [(.03, .30), (.48, .30)], [(.35, 1.1), (.35, -.1)]], 0.5),
            '7': ([[(.03, .945), (.44, .945)], [(.43, .96), (.15, -.1)]], 0.45),
            '8': ([[tuple(q) for q in curve([(0.24, 0.52, 0), (0.09, 0.63, 0), (0.09, 0.84, 0), (0.24, 0.945, 0), (0.39, 0.84, 0), (0.39, 0.63, 0), (0.24, 0.52, 0), (0.07, 0.38, 0), (0.07, 0.15, 0), (0.24, 0.055, 0), (0.41, 0.15, 0), (0.41, 0.38, 0), (0.24, 0.52, 0)], 4)[:, :2]]], 0.48),
            '9': ([[tuple(q) for q in curve([(0.4, 0.66, 0), (0.29, 0.5, 0), (0.13, 0.52, 0), (0.065, 0.7, 0), (0.12, 0.88, 0), (0.25, 0.945, 0), (0.38, 0.86, 0), (0.415, 0.62, 0), (0.36, 0.26, 0), (0.24, 0.055, 0)], 4)[:, :2]]], 0.48),
            'W': ([[(.04, 1.1), (.20, -.04)], [(.20, -.04), (.37, .98)], [(.37, .98), (.54, -.04)], [(.54, -.04), (.70, 1.1)]], 0.74)}[ch]


def lettered(m, text, x, y, h, color, z, gap=.13, thick=1.0, wide=1.0, kind=PLAIN):
    """A line of capitals painted on, its middle at x, standing on y. kind: PLASTER peels off a wall along with it. `color` is asked for each place, so strokes may cross."""
    L, at = [], 0.
    for ch in text:
        if ch == ' ': at += .36; continue
        s, w = capital(ch); L += [np.asarray(q, float) * (wide, 1) + (at * wide, 0) for q in s]; at += w + gap
    at -= gap; V = []
    for q in L:
        n = np.maximum(1, np.ceil(np.linalg.norm(np.diff(q, axis=0), axis=1) * h / .11)).astype(int) if len(q) < 6 else [1] * (len(q) - 1)
        c = np.concatenate([np.linspace(a, b, k, endpoint=False) for a, b, k in zip(q, q[1:], n)] + [q[-1:]]); d = np.gradient(c, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; s = np.column_stack([-d[:, 1], d[:, 0]]); hw = np.hypot(s[:, 0] * .078, s[:, 1] * .056)[:, None] * thick
        A, B, C = (c + s * hw * k for k in (1, 0, -1))
        for P, Q in ((A, B), (B, C)): V += [np.stack([P[:-1], Q[:-1], Q[1:]], 1), np.stack([P[:-1], Q[1:], P[1:]], 1)]
    V = np.concatenate(V); V[..., 1] = np.clip(V[..., 1], -.12 if ',' in text else 0, 1); V = np.concatenate([(V - (at * wide / 2, 0)) * h + (x, y), np.full((*V.shape[:2], 1), z)], -1)
    a = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0])[:, 2]; V[a < 0] = V[a < 0][:, ::-1]; V = V[np.abs(a) > 1e-7]; m.tris(V, np.tile((0., 0., 1.), (len(V), 3, 1)), '#ffffff', kind, solid=False); m.C[-1] = color(V)


def painted(m, L, y0, y1, wall, seed, ground, ink, lines, picture):
    """An advertisement painted on the back of a house, forty years of weather and then the lake ago. In the wall's own plane, facing +z."""
    wall, ground, ink = (rgb(c) if isinstance(c, str) else np.asarray(c, float) for c in (wall, ground, ink)); first = len(m.P)
    def gone(V, more=0.): q = V * (1, 1, 0); return np.clip(.20 + more + 1.5 * (fbm(q * .55 + seed, 3) - .42) + .75 * (noise(q * (5.5, .5, 1) + seed * 3) - .45) + .25 * np.clip((y0 + .5 - V[..., 1]) / .5, 0, 1), .10, .93)[..., None]
    paint = lambda c, more=0.: lambda V: c * (.92 + .16 * noise(V * 2.3)[..., None]) * (1 - gone(V, more)) + wall * gone(V, more)
    flat = lambda a, b, c, d, z, col, n=(1, 1): m.grid(lambda u, v: np.stack([a + (c - a) * u, b + (d - b) * v, 0 * u + z], -1), *n, col, PLASTER, True, solid=False)
    def disc(x, y, r, z, col, n=20): t = np.arange(n + 1) * TAU / n; q = np.stack([x + r * np.cos(t), y + r * np.sin(t), 0 * t + z], 1); V = np.stack([np.tile((x, y, z), (n, 1)), q[:-1], q[1:]], 1); m.tris(V, np.tile((0., 0., 1.), (n, 3, 1)), '#ffffff', PLASTER, solid=False); m.C[-1] = col(V)
    x0, x1 = .78, L - .78; flat(x0, y0, x1, y1, .009, paint(ground), (int((x1 - x0) / .14), int((y1 - y0) / .14)))
    for a, b, c, d in ((x0 + .10, y0 + .10, x1 - .10, y0 + .15), (x0 + .10, y1 - .15, x1 - .10, y1 - .10), (x0 + .10, y0 + .15, x0 + .15, y1 - .15), (x1 - .15, y0 + .15, x1 - .10, y1 - .15)): flat(a, b, c, d, .0125, paint(ink, .05), (max(1, int((c - a) / .2)), max(1, int((d - b) / .2))))
    for text, x, y, h, wide in lines:
        if h > .5: lettered(m, text, x + h * .055, y - h * .055, h, paint(ground * .42, .08), .0120, wide=wide, kind=PLASTER)          # and its shadow, as signwriters do
        lettered(m, text, x, y, h, paint(ink), .0155, wide=wide, kind=PLASTER)
    picture(flat, disc, paint, ink, ground); m.shadeless = getattr(m, 'shadeless', set()) | set(range(first, len(m.P)))
    m.proud = {**getattr(m, 'proud', {}), **{i: 2.2 * float(local(m, i)[..., 2].mean()) for i in range(first, len(m.P))}}          # in a puddle walls are drawn too roughly for coats of paint this thin, so there each stands further off


# a sign reaches from .78 to L - .78 and from sh + .22 to H - .30; house() leaves the wall off behind it
def ad_bus(m, L, sh, H, wall):
    def bus(flat, disc, paint, ink, ground):
        x, y = 2.02, sh + .62; red = rgb('#a8452e'); dark = rgb('#2b2622')
        flat(x - .62, y + .16, x + .62, y + .98, .0155, paint(red), (9, 6)); flat(x - .56, y + .98, x + .50, y + 1.06, .0155, paint(ink), (8, 1)); flat(x + .62, y + .16, x + .80, y + .56, .0155, paint(red), (2, 3)); flat(x - .62, y + .47, x + .62, y + .52, .019, paint(ink), (8, 1))
        for i in range(4): flat(x - .55 + i * .285, y + .60, x - .55 + i * .285 + .22, y + .87, .019, paint(ink), (2, 2))
        for q in (-.34, .44): disc(x + q, y + .16, .185, .019, paint(dark)); disc(x + q, y + .16, .085, .0225, paint(ink))
        for i, w in enumerate((.42, .30, .36)): flat(x - .76 - w * .35, y + .30 + i * .20, x - .70, y + .325 + i * .20, .0155, paint(ink), (2, 1))          # it is going at some speed
    painted(m, L, sh + .22, H - .30, wall, 5, '#2f5a63', '#f1e3c0', [('THE NOON BUS', L / 2 + .98, sh + 1.42, .72, .86), ('NEVER LATE', L / 2 + .98, sh + .52, .58, .98)], bus)


def ad_balsam(m, L, sh, H, wall):
    def bottle(flat, disc, paint, ink, ground):
        x, y = L - 1.75, sh + .50; g = rgb('#33604a')
        flat(x - .30, y, x + .30, y + .95, .0155, paint(g), (4, 7)); disc(x - .12, y + .95, .18, .0155, paint(g)); disc(x + .12, y + .95, .18, .0155, paint(g)); flat(x - .12, y + .95, x + .12, y + 1.36, .0155, paint(g), (2, 3)); flat(x - .16, y + 1.24, x + .16, y + 1.31, .019, paint(g * .7), (2, 1)); flat(x - .10, y + 1.36, x + .10, y + 1.50, .0155, paint(rgb('#9a6b3f')), (2, 1))
        flat(x - .25, y + .16, x + .25, y + .72, .019, paint(rgb('#f1e3c0')), (3, 4)); flat(x - .019, y + .42, x + .019, y + .64, .0225, paint(g), (1, 2)); [disc(x + a, y + b, .052, .026, paint(ink), 12) for a, b in ((-.10, .44), (0, .40), (.10, .44), (-.055, .33), (.055, .33), (0, .26))]
    painted(m, L, sh + .22, H - .30, wall, 11, '#e6c98c', '#9c3b2a', [('ELDER BALSAM', L / 2 - .92, sh + 1.42, .72, .92), ('COUGHS, CHILLS & MONDAYS', L / 2 - .92, sh + .60, .42, .92)], bottle)


def house_name(m, L, sh, wall, name, ink='#2f5a7c'):
    """What the house is, in letters two hands high between its floors, with a line under them. Faded where the rain ran."""
    wall, ink = rgb(wall), rgb(ink)
    def col(V): q = V * (1, 1, 0); g = np.clip(.10 + .9 * (fbm(q * .7 + 5, 3) - .42) + .6 * (noise(q * (6, .5, 1) + 40) - .45), .04, .55)[..., None]; return (ink * (.9 + .2 * noise(V * 3)[..., None])) * (1 - g) + wall * g
    lettered(m, name, L / 2, sh + .22, .48, col, .0095, gap=.26, thick=1.55, wide=1.08, kind=PLASTER)
    m.grid(lambda u, v: np.stack([L / 2 + (u - .5) * 2.5, sh + .115 + .035 * v, 0 * u + .0095], -1), 26, 1, col, PLASTER, solid=False)


def shutter(m, sx, w, h, c, rng):
    """A louvred shutter, hinged at x = 0 and reaching to sx * w. Here and there a slat has gone, and one or two have slipped."""
    c = tint(c, rng, .92, 1.06); st, cx = .062, sx * w / 2; mid = h * rng.choice([.5, .56]); rails = [(0, .105), (mid - .04, mid + .04), (h - .085, h)]
    for x in (st / 2, w - st / 2): m.box((st, h, .042), tint(c, rng, .95, 1.04), WOOD, .008, pos=(sx * x, h / 2, 0), solid=False)
    for a, b in rails: m.box((w - 2 * st + .004, b - a, .036), tint(c, rng, .95, 1.04), WOOD, .006, pos=(cx, (a + b) / 2, 0), solid=False)
    P, N, K, U, V = [], [], [], [], []; x0, x1 = cx - w / 2 + st - .004, cx + w / 2 - st + .004
    def quad(a, b, n, sh, tip=0.):                            # a and b: (y, z) of its lower and upper edge
        q = [(x0, *a), (x1, a[0] + tip, a[1]), (x1, b[0] + tip, b[1]), (x0, *b)]
        for t in ((0, 1, 2), (0, 2, 3)): P.append([q[i] for i in t]); N.append([(0, *n)] * 3); K.append([c * sh] * 3); U.append([q[i][0] for i in t]); V.append([q[i][1] for i in t])
    for (_, a), (b, _) in zip(rails, rails[1:]):
        n = max(1, round((b - a) / .058)); d = (b - a) / n
        for i in range(n):
            if rng.random() < .035: continue
            y = a + i * d; sh = rng.uniform(.90, 1.08); e = rng.normal(0, .003); k = -(.02 + 8 * abs(e)) * (1 if e > 0 else 0) if abs(e) > .0062 else 0          # the odd one has dropped at one end
            quad((y - .008, -.013 - e), (y + d + .004, .013), (-.40, .92), sh, k); quad((y - .008, -.013 - e), (y + d + .004, .013), (.40, -.92), sh * .97, k)          # they shed the rain when it's shut, so they slope up and out at you when it's open
    m.tris(P, N, np.array(K), PAINT, 0.0, False, [np.array(U), np.array(V)])
    for y in (.05, h - .042):
        with m.at((0, y, .021)): hinge(m, min(.30, w * .62), .034, rng, sx, (-.004, -.075), c, .032 if y < .1 else .24)
    for x, y in ((st / 2, .05), (w - st / 2, .05), (w - st / 2, h - .042), (w - st / 2, mid), (st / 2, mid)): nail(m, (sx * x, y, .021), 2, 1, .0055, c * .8, WOOD)          # the pegs of its joints
    with m.at((sx * (w - .030), mid + .10, .021)): m.box((.014, .050, .004), IRONB, METAL, 0, pos=(0, 0, .002), solid=False); m.tube(loop(.014, 11, 'xy', (0, -.016, .009)), .0026, IRONL, METAL, 5, solid=False)          # and a ring to pull it by
    m.box((w, h, .04), c, WOOD, 0, pos=(cx, h / 2, 0)); drop(m)

def straw(m, w, d, y, rng, n=50, k=12, L=.10):
    """Packing straw filling w x d, about as high as y."""
    q0 = rng.uniform(0, 50); bed = lambda x, z: y + .085 * (noise(np.stack([x * 11 + q0, z * 11, x * 0], -1)) - .5) + .030 * noise(np.stack([x * 34 + q0, z * 34, x * 0 + 5], -1))
    m.grid(lambda u, v: np.stack([(u - .5) * w, bed((u - .5) * w, (.5 - v) * d), (.5 - v) * d], -1), k, max(3, int(k * d / w)), lambda V: rgb('#8a7038') * (.35 + 1.0 * noise(V * 21 + q0) * np.clip((V[..., 1] - y + .06) / .09, .2, 1))[..., None], CLOTH, solid=False)
    for i in range(n):                                       # every stalk its own way, some caught between the boards
        c0 = rng.uniform(-.46, .46, 2) * (w, d); a = rng.uniform(0, TAU); l = L * rng.uniform(.5, 1.3); t = np.linspace(-1, 1, 4)[:, None]; b = np.array([math.cos(a), math.sin(a)]); xz = np.clip(c0 + b * t * l + np.array([-b[1], b[0]]) * (t * t) * rng.normal(0, .018), (-w / 2, -d / 2), (w / 2, d / 2))
        h = bed(xz[:, 0], xz[:, 1]); m.tube(np.stack([xz[:, 0], h.max() * .5 + h * .5 + .002 + rng.uniform(0, .010) + t[:, 0] * rng.normal(0, .012), xz[:, 1]], 1), rng.uniform(.0016, .0027), tint('#c2a55c', rng, .55, 1.12), CLOTH, 3, solid=False)


def crate(m, rng, s=.62, lid=None, hung=False, fill=None):
    """With a lid: a packing case, bound with iron. Without: a fruit tray. fill: straw, jars, plates."""
    r = own(rng); lid = r.random() < .6 if lid is None else lid; wt = wet(m)
    if not lid: return tray(m, r, s, fill)
    hh = s; n = 4; bh = (hh - .02) / n; c = r.choice(['#8f7350', '#a08a66', '#80664a']); f = s / .62
    m.box((s, hh, s), WOODC, WOOD, .02, pos=(0, hh / 2, 0)); drop(m)
    m.box((s - .05, hh - .05, s - .05), '#241d17', PLAIN, 0, pos=(0, (hh - .05) / 2 + .01, 0), solid=False)          # dark between the boards
    for sx in (-1, 1):
        for sz in (-1, 1): plank(m, (.045, hh - .01, .045), WOODC, (sx * (s / 2 - .045), hh / 2, sz * (s / 2 - .045)), r, solid=False)
    for i in range(n):
        y = .012 + (i + .5) * bh
        for sg in (-1, 1):
            plank(m, (s, bh - r.uniform(.006, .016), .018), c, (0, y, sg * (s / 2 - .011)), r, wob=.5, nails=[(q, r.uniform(-.4, .4)) for q in (-.89, .89)], solid=False, face=2 * sg)
            plank(m, (.018, bh - r.uniform(.006, .016), s - .042), c, (sg * (s / 2 - .011), y, 0), r, wob=.5, solid=False)
    for sg in (-1, 1):                                        # battens on the ends, and a rope to lift it by
        for q in (-1, 1): plank(m, (.020, hh - .03, .07), WOODC, (sg * (s / 2 + .008), hh / 2, q * (s / 2 - .06)), r, nails=[(a, 0) for a in (-.8, -.3, .3, .8)], solid=False, face=0)
        x = sg * (s / 2 + .012); rod(m, [(x - sg * .02, hh * .70, -.13 * f), (x + sg * .018, hh * .69, -.12 * f), (x + sg * .03, hh * .58, -.05 * f), (x + sg * .03, hh * .575, .05 * f), (x + sg * .018, hh * .69, .12 * f), (x - sg * .02, hh * .70, .13 * f)], .011, ROPE, LAID, n=4)
    for i in range(4): plank(m, (s + .002, .018, s / 4 - r.uniform(.004, .012)), c, (0, hh + .006, -s / 2 + (i + .5) * s / 4), r, wob=.5, nails=[(q, .0) for q in (-.9, .9)], solid=False, face=1)
    j = len(m.P)
    for sx in (-1, 1):                                        # two iron straps right round it, nailed at every turn
        x = sx * s * .27
        for sg in (-1, 1): m.box((.026, hh - .001, .003), IRONB, METAL, 0, pos=(x, hh / 2 + .0163, sg * (s / 2 + .0036)), solid=False); [nail(m, (x, y, sg * (s / 2 + .0050)), 2, sg, .0055) for y in (hh * .10, hh * .64, hh * .92)]
        m.box((.026, .0030, s + .010), IRONB, METAL, 0, pos=(x, hh + .0176, 0), solid=False)
    rusty(m, j, .55 if wt else .15)
    if wt:
        for sx in (-1, 1): [rust(m, sx * s * .27 + dx * .013, y, s / 2 + .0024, r.uniform(.06, .12) * f, r.uniform(.010, .020), r, c) for y in (hh * .64, hh * .92) for dx in (-1, 1) if r.random() < .7]
    if hung:
        for i in range(4): plank(m, (s, .016, s / 4 - r.uniform(.004, .012)), c, (0, .004, -s / 2 + (i + .5) * s / 4), r, wob=.3, nails=[(q, .0) for q in (-.9, .9)], solid=False, face=-1)          # its floor, for one you can get under
    with m.at((r.uniform(-.05, .05) * s, .012 + 2.5 * bh - .002, s / 2 - .0008), roll=r.normal(0, 3), scale=bh * .74):          # an anchor, stencilled on one board with the breaks a stencil needs
        ink = lambda V: rgb(INK) * (1.0 + 1.5 * (noise(V * 26 + s * 9) > .66))[..., None]
        def patch(f, n=1): m.grid(lambda u, v: np.concatenate([f(u, v), 0 * u[..., None]], -1), n, 1, ink, PLAIN, solid=False)
        def bar(x0, y0, x1, y1): patch(lambda u, v: np.stack([x0 + (x1 - x0) * u, y0 + (y1 - y0) * v], -1), 3)
        def arc(cx, cy, r0, r1, a0, a1, n=8): patch(lambda u, v: np.stack([cx + (r0 + (r1 - r0) * v) * np.cos(a0 + (a1 - a0) * (1 - u)), cy + (r0 + (r1 - r0) * v) * np.sin(a0 + (a1 - a0) * (1 - u))], -1), n)
        for g in (0, math.pi): arc(0, .385, .050, .105, g + .22, g + math.pi - .22)
        bar(-.036, -.34, .036, .15); bar(-.22, .175, .22, .235); arc(0, -.05, .33, .41, -math.pi / 2 + .16, -.30); arc(0, -.05, .33, .41, math.pi + .30, math.pi * 1.5 - .16)
        for g in (-1, 1): m.tris([[(g * .27, -.10, 0), (g * .47, -.10, 0), (g * .40, .06, 0)][::g]], [[(0, 0, 1)] * 3], INK, PLAIN, 0.0, False)

def tray(m, rng, s=.62, fill=None):
    """A fruit grower's tray: thin pine slats with daylight between them, hand holes in the ends, his label pasted on."""
    r = rng; wt = wet(m); fill = fill or r.choice(['straw', 'jars', 'straw']); f = s / .62; W, D, H = s, .66 * s, .52 * s; t = .009 * f; c = PINE; e = W / 2 - .008 * f; j0 = len(m.P)
    m.box((W, H, D), c, WOOD, .01, pos=(0, H / 2, 0)); drop(m)
    for i in range(5): plank(m, (W - .02 * f, t, D / 5 - .010 * f), c, (0, .012 * f, -D / 2 + (i + .5) * D / 5), r, .002, .15, solid=False)
    for sx in (-1, 1):
        for sz in (-1, 1): m.box((.026 * f, H - .01, .026 * f), tint('#b28d5e', r), WOOD, .003, pos=(sx * (e - .021 * f), H / 2 + .008 * f, sz * (D / 2 - .025 * f)), fine=True, solid=False)
        hx, hy = .055 * f, .014 * f; y1 = H - .048 * f; bh = .118 * f                 # the end boards, the top one with a hole to get a hand in
        m.box((.016 * f, H * .52, D - .02 * f), tint(c, r), WOOD, .003, pos=(sx * e, H * .27, 0), fine=True, solid=False); col = tint(c, r, .92, 1.08); yb, yt = H * .545, H + .006 * f
        a = D / 2 - .01 * f; holed(m, [(-a, yb), (a, yb), (a, yt), (-a, yt)], (0, y1), hx, hy, lambda x, y, s, sx=sx: (sx * (e + s * .008 * f) + 0 * x, y, x), col)
    h = .078 * f; off = int(r.integers(3)) if wt else -1
    for sg in (-1, 1):
        for i in range(3):
            y = .014 * f + h / 2 + i * (H - h - .008 * f) / 2; bad = sg > 0 and i == off
            plank(m, (W + .004, h, t), c, (0, y, sg * (D / 2 - t / 2)), r, .002, .4, nails=[(q, u) for q in (-.955, .955) for u in (-.4, .4)], solid=False, face=2 * sg, yaw=0) if not bad else plank(m, (W + .004, h, t), c, (0, y - .004, sg * (D / 2 + .012 * f)), r, .002, .1, nails=[(-.955, .3)], solid=False, face=2, yaw=-2.6, roll=-1.6)          # one has sprung its nails
    i = 1 if off != 1 else 2; y = .014 * f + h / 2 + i * (H - h - .008 * f) / 2
    with m.at((r.uniform(-.05, .05) * f, y, D / 2 + .0012), roll=r.normal(0, 2.0), scale=f):          # what's left of the label
        x = np.linspace(-.085, .085, 12); top, bot = .031 - np.r_[r.uniform(0, .004, 8), r.uniform(.006, .034, 4)], -.031 + r.uniform(0, .003, 12); P, C_ = [], []
        for a in range(11): P += [[(x[a], bot[a], 0), (x[a + 1], bot[a + 1], 0), (x[a + 1], top[a + 1], 0)], [(x[a], bot[a], 0), (x[a + 1], top[a + 1], 0), (x[a], top[a], 0)]]
        m.tris(P, np.tile((0., 0., 1.), (22, 3, 1)), '#e6d8b2', PLAIN, solid=False)
        disc = lambda cx, cy, rr, c, z, sq=1.: m.tris([[(cx, cy, z), (cx + rr * C(a), cy + rr * sq * Sn(a), z), (cx + rr * C(a + .5236), cy + rr * sq * Sn(a + .5236), z)] for a in np.arange(12) * TAU / 12], np.tile((0., 0., 1.), (12, 3, 1)), c, PLAIN, solid=False)
        m.quad((-.080, -.026, .0006), (.045, -.026, .0006), (.045, .022, .0006), (-.080, .022, .0006), '#3f6f7a', PLAIN, (0, 0, 1), solid=False); disc(-.050, -.003, .0165, '#b8412f', .0012, .92); disc(-.042, -.004, .0130, '#cf6a3c', .0015); m.quad((-.051, .010, .0018), (-.048, .010, .0018), (-.044, .021, .0018), (-.047, .021, .0018), '#4a3420', PLAIN, (0, 0, 1), solid=False)
        m.tris([[(-.045, .017, .0018), (-.030, .013, .0018), (-.027, .021, .0018)]], [[(0, 0, 1)] * 3], '#7f9a4a', PLAIN, solid=False); lettered(m, 'VAL', .012, -.012, .022, lambda V: np.ones(V.shape) * rgb('#f0e2bd'), .0014)
    m.box((W - .036 * f, H - .115 * f, D - .026 * f), '#4d4024', CLOTH, 0, pos=(0, .018 * f + (H - .115 * f) / 2, 0), solid=False); straw(m, W - .034 * f, D - .024 * f, H - .085 * f, r, 46, 11, .10 * f)
    for _ in range(26):                                      # and what sticks out between the slats
        x, y, sg = r.uniform(-.44, .44) * W, r.uniform(.05, .75) * H, r.choice([-1, 1]); a = r.normal(0, .35); q = np.array([C(a), Sn(a), 0]) * r.uniform(.03, .07) * f; o = np.array([x, y, sg * (D / 2 - .011 * f)]); m.tube([o - q, o + (0, 0, sg * r.uniform(0, .004)), o + q], r.uniform(.0014, .0022), tint('#c2a55c', r, .5, 1.05), CLOTH, 3, solid=False)
    if fill == 'jars':
        for k in range(4):
            with m.at(((k - 1.5) * .125 * f, H - .125 * f + r.uniform(0, .02), r.uniform(-.09, .09) * f), yaw=r.uniform(0, 360), pitch=r.uniform(4, 22)): jar(m, r, .95 * f)
    elif fill == 'plates':                                   # somebody had begun to pack
        for k in range(5):
            with m.at((-.17 * f + k * .030, H - .022, .01), roll=-82 + r.normal(0, 2), yaw=r.normal(0, 3)): plate(m, r, .112 * f, CHALK, '#3a5f73')
        with m.at((.13 * f, H - .075, -.05 * f), yaw=30, roll=24): mug(m, r, '#a8433a')
        with m.at((.17 * f, H - .072, .08 * f), yaw=200, pitch=70): mug(m, r, '#d8c69c')
    if wt: stood(m, j0, .05)


# ---- the joiner ----
def leg(h, top=.12, r=.03, foot=True):
    """A turned leg's profile, floor up, below a square block."""
    H = h - top; q = [(0, 0), (r * .62, 0), (r * .80, .012), (r * .86, .035), (r * .6, .06), (r * .72, .075), (r * .72, .085), (r * .66, .10), (r * 1.02, H * .62), (r * .95, H * .78), (r * .66, H * .86), (r * .95, H * .885), (r * .95, H * .91), (r * .7, H * .93), (r * 1.1, H * .985), (r * .9, H)]
    q = np.array(q); mid = q[2:-1]; a, b = mid + (q[1:-2] - mid) * .22, mid + (q[3:] - mid) * .22; return [*map(tuple, q[:2]), *(tuple(p) for k in zip(a, b) for p in k), tuple(q[-1])]          # no chisel leaves a bead with a corner round its middle

def table(m, rng, w=1.5, d=.8, h=.795, wood=None, drawer=None):
    """A kitchen table. wood: pine (its legs painted), oak, walnut, drift. drawer: shut, open, stuck (swollen, it goes in no further) or gone."""
    r = own(rng); wt = wet(m); wood = wood or r.choice(['pine', 'oak', 'walnut']); drawer = drawer or r.choice(['open', 'stuck', 'gone'] if wt else ['shut', 'open']); j0 = len(m.P)
    c, lc, box = dict(pine=(PINE, '#7d9a8f', PINE), oak=(OAK, OAK, PINE), walnut=('#6b4a35', WALNUT, OAK), drift=(DRIFT, DRIFT, DRIFT))[wood]
    n = 5; bw = d / n; gap = r.uniform(.002, .0045, n) if wt else np.full(n, .0025)
    for i in range(n): plank(m, (w - .19, .034, bw - gap[i]), c, (0, h - .017 + (r.normal(0, .0007) if wt else 0), -d / 2 + (i + .5) * bw), r, .006, .12, solid=False)
    for s in (-1, 1):
        plank(m, (.10, .036, d + .004), c, (s * (w / 2 - .048), h - .017, 0), r, .008, .1, solid=False)
        for z in (-.36, -.12, .12, .36): nail(m, (s * (w / 2 - .066), h + .0005, z * d), 1, 1, .0055, WALNUT, WOOD)          # pegged on, so it can move
    if wood == 'pine': knots(m, [(r.uniform(-w / 2 + .15, w / 2 - .15), -d / 2 + (int(r.integers(n)) + r.uniform(.25, .75)) * bw, r.uniform(.006, .013)) for _ in range(7)], PINE, h + .0012)
    for _ in range(9):                                        # where a knife slipped
        x, z, a, L = r.uniform(-.5, .5) * w * .7, r.uniform(-.2, .42) * d, r.normal(0, .8), r.uniform(.03, .10); u, v = np.array([C(a), 0, Sn(a)]) * L / 2, np.array([-Sn(a), 0, C(a)]) * .0009; o = np.array([x, h + .0014, z]); m.tris([[o - u, o + v, o + u], [o - u, o + u, o - v]], np.tile((0., 1., 0.), (2, 3, 1)), rgb(c) * .34, PLAIN, solid=False)
    m.box((w, .04, d), WOODL, WOOD, pos=(0, h - .02, 0)); drop(m)
    lx, lz = w / 2 - .13, d / 2 - .11
    for x in (-lx, lx):
        for z in (-lz, lz):
            with m.at((x, 0, z)): turned(m, leg(h - .036, .13, .036), lc, 12); m.box((.072, .13, .072), lc, WOOD, .006, pos=(0, h - .036 - .065, 0), fine=True, solid=False)
            for y in (h - .065, h - .115): nail(m, (x + .007, y, z + math.copysign(.0365, z)), 2, int(math.copysign(1, z)), .005, WALNUT if wood != 'pine' else '#b08a5c', WOOD)
    for s in (-1, 1): m.box((.022, .10, 2 * lz - .07), lc, WOOD, .004, pos=(s * lx, h - .09, 0), fine=True, solid=False)
    m.box((2 * lx - .07, .10, .022), lc, WOOD, .004, pos=(0, h - .09, -lz), fine=True, solid=False)
    e = .225
    for s in (-1, 1): m.box((lx - e - .035, .10, .022), lc, WOOD, .004, pos=(s * ((lx - .035 + e) / 2), h - .09, lz), fine=True, solid=False); m.box((.018, .020, 2 * lz - .03), box, WOOD, 0, pos=(s * (e - .004), h - .135, 0), solid=False)          # what the drawer runs on
    m.box((2 * e + .004, .014, .026), lc, WOOD, .003, pos=(0, h - .133, lz), fine=True, solid=False); m.box((2 * e, .012, .022), lc, WOOD, .003, pos=(0, h - .042, lz), fine=True, solid=False)
    if drawer != 'gone':
        o = dict(shut=0, open=r.uniform(.10, .16), stuck=.022)[drawer]; L = 2 * lz - .08
        with m.at((0, h - .126, lz + .008 + o), yaw=r.choice([-1, 1]) * (2.6 if drawer != 'shut' and wt else .3), pitch=1.6 if drawer == 'open' else 0):
            m.box((2 * e - .010, .076, .020), lc, WOOD, .005, pos=(0, .040, 0), fine=True, solid=False)
            for s in (-1, 1):
                m.box((.011, .060, L), box, WOOD, 0, pos=(s * (e - .014), .034, -L / 2 - .010), solid=False)
                for y in (.014, .032, .050): m.tris([[(s * (e - .0082), y - .005, -.010), (s * (e - .0082), y + .005, -.010), (s * (e - .0082), y + .0075, -.027)], [(s * (e - .0082), y - .005, -.010), (s * (e - .0082), y + .0075, -.027), (s * (e - .0082), y - .0075, -.027)]], np.tile((float(s), 0., 0.), (2, 3, 1)), rgb(box) * .55, PLAIN, solid=False)          # dovetails
            m.box((2 * e - .03, .008, L), box, WOOD, 0, pos=(0, .012, -L / 2 - .010), solid=False); m.box((2 * e - .03, .052, .010), box, WOOD, 0, pos=(0, .034, -L - .005), solid=False)
            with m.at((0, .040, .010), pitch=90): turned(m, [(.008, 0), (.007, .012), (.016, .02), (.014, .028), (0, .031)], BRASS, 10, METAL, False)
            if wt and drawer == 'open':
                with m.at((0, .016, 0)): silt(m, -e + .02, -.20, e - .02, -.010, r, .022, 'f', 8, .30)
    if wt:
        stood(m, j0, r.uniform(.07, .11))

def rush(m, c4, ridge, sh, rng, sag=.016, old=1.0, torn=False):
    """A rush seat: cord over each rail and in to the mitre, where it turns the corner. c4: its corners, going round; ridge: half the length of the seam in the middle."""
    inner = np.array([(-ridge, 0), (ridge, 0), (ridge, 0), (-ridge, 0)]); P, N, C_ = [], [], []
    for e in range(4):
        a, b, ia, ib = c4[e], c4[(e + 1) % 4], inner[e], inner[(e + 1) % 4]; L = np.linalg.norm(b - a); t = (b - a) / L; out = np.array([-t[1], t[0]]); out = out * np.sign(out @ (a + b) + 1e-9); n = int(L / .0125); s0, s1 = (ia - a) @ t / L, (ib - a) @ t / L
        for i in range(n):
            col = tint('#a8946c', rng, .78, 1.12) * old; cut = torn and e == 0 and abs(i / n - .56) < .20 + rng.normal(0, .02); fr = rng.uniform(.25, .6); R = []; hang = rng.uniform(.03, .10); curl = rng.normal(0, .012)
            for q, side in ((-1, -1), (0, 0), (1, 1)):
                f = (2 * i + 1 + q) / 2 / n; A = a + (b - a) * f; B = np.array([np.interp(f, [0, s0, max(s1, s0 + 1e-6), 1], [w[k] for w in (a, ia, ib, b)]) for k in (0, 1)]); up = .0042 * (q == 0); j_ = lambda w: sh + .013 - sag * w + up
                on = lambda p, y: (p[0], y, p[1]); at = lambda w: A + (B - A) * w
                R.append([on(A - out * .030, sh - .031), on(A + out * (.003 + up), sh - .020), on(A + out * (.003 + up), sh - .001), on(at(.12), j_(.12)), *([on(at(1), j_(1))] if not cut else [on(at(fr), j_(fr) - .004), on(at(fr + .06) + t * curl, j_(fr) - hang)])])
            R = np.array(R); k = R.shape[1]; o3 = np.array([out[0], 0, out[1]]); t3 = np.array([t[0], 0, t[1]]); base = np.array([-o3 * .2 - (0, 1, 0), o3 - (0, .45, 0), o3 + (0, .55, 0), o3 * .15 + (0, 1, 0), (0, 1., 0), o3 * -1.][:k])
            M = norm(np.stack([norm(base) - t3 * .75, norm(base), norm(base) + t3 * .75])); shade = np.array([.42, 1.12, .42])[:, None, None] * col * np.ones((3, k, 1))
            for u in (0, 1):
                for v in range(k - 1):
                    for tri in (((u, v), (u + 1, v), (u + 1, v + 1)), ((u, v), (u + 1, v + 1), (u, v + 1))): P.append([R[x] for x in tri]); N.append([M[x] for x in tri]); C_.append([shade[x] for x in tri])
    m.tris(P, N, np.array(C_), CLOTH, solid=False)
    P, N, C_ = [], [], []                                     # and back underneath, the same way: what holds it up
    for e in range(4):
        a, b, ia, ib = c4[e], c4[(e + 1) % 4], inner[e], inner[(e + 1) % 4]; L = np.linalg.norm(b - a); t = (b - a) / L; out = np.array([-t[1], t[0]]); out = out * np.sign(out @ (a + b) + 1e-9); n = int(L / .0165); r = own(rng)
        for i in range(n):
            if torn and e == 0 and abs(i / n - .56) < .20: continue
            f = np.array([2 * i, 2 * i + 1, 2 * i + 2]) / 2 / n; A = a + (b - a) * f[:, None] - out * .026; B = ia + (ib - ia) * np.clip((f * L - (ia - a) @ t) / max((ib - ia) @ t, 1e-6), 0, 1)[:, None]; col = tint('#8d7b58', r, .72, 1.08) * old
            y = sh - .031 - np.array([0, .0045, 0]); q = [[(A[k][0], y[k], A[k][1]) for k in range(3)], [(B[k][0], y[k] + .010 - sag, B[k][1]) for k in range(3)]]; w = [norm(np.array([t[0] * s, -.8, t[1] * s])) for s in (-.8, 0, .8)]; d = [col * .45, col * 1.1, col * .45]
            for k in (0, 1):
                for tri in (((0, k), (1, k), (1, k + 1)), ((0, k), (1, k + 1), (0, k + 1))): P.append([q[u][v] for u, v in tri]); N.append([w[v] for u, v in tri]); C_.append([d[v] for u, v in tri])
    m.tris(P, N, np.array(C_), CLOTH, solid=False)


def chair(m, rng, wood=None, seat=None):
    """Ladder back, rush seat. seat: whole, or torn through."""
    r = own(rng); wt = wet(m); wood = wood or r.choice(['pine', 'oak', 'walnut', 'blue']); seat = seat or ('torn' if wt and r.random() < .3 else 'whole'); j0 = len(m.P)
    c, sl = dict(pine=('#b98f5e', PINE), oak=(OAK, '#b98249'), walnut=(WALNUT, '#5e4030'), drift=(DRIFT, DRIFT), blue=('#5d8296', '#5d8296'))[wood]
    sh = .45; w0, w1, d = .205, .175, .19                      # wider in front than behind
    for s in (-1, 1):
        with m.at((s * w0, 0, d), roll=s * 1.6, pitch=-1.0): turned(m, [(0, 0), (.013, 0), (.017, .03), (.020, .14), (.014, .165), (.021, .18), (.021, .19), (.015, .205), (.020, .33), (.021, .44), (.019, .466), (.011, .474), (0, .476)], c, 10)
        rod(m, [(s * (w1 + .012), 0, -d - .035), (s * w1, .22, -d - .005), (s * w1, .46, -d), (s * w1, .70, -d - .035), (s * w1, .93, -d - .10)], [.013, *[.018] * 11, *[.0165] * 12, .012], c, WOOD, 9, 6, solid=True)
        with m.at((s * w1, .925, -d - .10), pitch=-16): turned(m, [(.012, 0), (.009, .008), (.019, .025), (.016, .04), (.006, .052), (0, .055)], c, 10, solid=False)
        for y in (.13, .29): m.tube([(s * (w0 - .002), y, d), (s * (w0 + w1) / 2, y, 0), (s * (w1 + .004), y, -d - .012)], [.0075, .0115, .0075], c, WOOD, 7, solid=False)
    m.tube([(-w0, .19, d), (0, .19, d), (w0, .19, d)], [.008, .0125, .008], c, WOOD, 7, solid=False); m.tube([(-w1, .24, -d), (0, .24, -d), (w1, .24, -d)], [.008, .0115, .008], c, WOOD, 7, solid=False)
    gone = 1 if wt and r.random() < .3 else -1                  # a slat may have dropped out of its slots
    for i, (y, hh, z) in enumerate(((.60, .055, -.022), (.72, .058, -.045), (.845, .075, -.078))):         # curved slats, their tops bowed
        if i == gone: continue
        m.grid(lambda u, v, y=y, hh=hh, z=z: slab(u, v, 2 * w1 - .01, hh, .013, y, -d + z, .035, .014), 9, 7, tint(sl, r), WOOD, solid=False); m.N[-1] = -m.N[-1]
        for s in (-1, 1): nail(m, (s * w1, y, -d + z * .98 + .0165 - (.004 if i == 2 else 0)), 2, 1, .0035, WALNUT, WOOD)
    rush(m, np.array([(-w0 - .012, d + .016), (w0 + .012, d + .016), (w1 + .012, -d - .014), (-w1 - .012, -d - .014)]), .055, sh, r, .016 + .014 * wt, .8 if wt else 1.0, seat == 'torn')
    m.box((.40, .03, .39), '#8f7c56', CLOTH, .012, pos=(0, sh - .012, 0)); drop(m)
    if wt: stood(m, j0, r.uniform(.06, .10))

def slab(u, v, L, h, t, y, z, bow, arch):
    """A bent board as one wrapped surface: u along, v round its section."""
    a = v * TAU; cx, cy = np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .5, np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .35; s = u * 2 - 1
    return np.stack([-s * L / 2, y + cy * h / 2 + np.where(cy > 0, arch * (1 - s * s), 0), z + cx * t / 2 - bow * (1 - s * s)], -1)


def pallet(m, x, y, z, w=.76, d=1.04):
    """Slats on three bearers, to keep sacks off the damp of a floor: 68 mm high."""
    r = np.random.default_rng(31); n = 8
    with m.at((x, y, z)):
        for s in (-1, 0, 1): plank(m, (.07, .045, d), WOODD, (s * (w / 2 - .06), .0225, 0), r, .004, .06)
        for i in range(n): plank(m, (w, .022, d / n - .022), WOODL, (0, .057, -d / 2 + (i + .5) * d / n), r, .003, .16)


def bed(m, rng, wood=None, quilt=None):
    """A turned bedstead, ticking, a sheet with a hollow in it and a patchwork thrown back. wood: walnut, oak, pine, green. quilt: 0 to 3."""
    r = own(rng); wt = wet(m); j0 = len(m.P); wood = wood or r.choice(['walnut', 'oak', 'pine', 'green']); quilt = int(r.integers(4)) if quilt is None else quilt; pc, bc = dict(walnut=(WALNUT, '#5e4030'), oak=(OAK, '#b98249'), pine=('#b98f5e', PINE), green=('#5f7f6a', '#6f907a'))[wood]
    for z, top in ((-1.02, 1.02), (1.02, .66)):
        for s in (-1, 1):
            with m.at((s * .50, 0, z)):
                turned(m, [(0, 0), (.026, 0), (.036, .03), (.030, .07), (.038, .10), (.038, .12)], pc, 22); m.box((.076, .32, .076), pc, WOOD, .008, pos=(0, .263, 0), fine=True)
                turned(m, [(.036, .42), (.024, .45), (.036, .48), (.030, .54), (.024, top - .14), (.034, top - .12), (.034, top - .10), (.020, top - .085), (.036, top - .045), (.034, top - .02), (.018, top), (.010, top + .008), (0, top + .01)], pc, 22)
        n = 6; bh = top - .16
        for i in range(n): plank(m, (.972 / n - .004, bh - .42 + .045 * (1 - ((i + .5) / n * 2 - 1) ** 2), .018), bc, (-.486 + (i + .5) * .972 / n, .42 + (bh - .42) / 2, z), r, .005, .1)
        m.grid(lambda u, v, z=z: slab(u, v, .985, .07, .036, bh - .005, z, 0, .05), 12, 8, pc, WOOD, solid=False); m.N[-1] = -m.N[-1]; m.box((.94, .07, .034), pc, WOOD, .008, pos=(0, .40, z), fine=True)
    for s in (-1, 1): plank(m, (.03, .18, 1.98), pc, (s * .485, .333, 0), r, .008, .05)
    # mattress: striped ticking with corded edges, and a sheet over it, dipped where someone slept
    def rim(t, a, c, r):                                    # once round a rounded rectangle, t from 0 to 1
        sx, sz = a - r, c - r; q = np.array([2 * sz, r * math.pi / 2, 2 * sx, r * math.pi / 2] * 2); e = np.cumsum(q); d = (t % 1) * e[-1]; k = int(np.searchsorted(e, d, 'right')); k = min(k, 7); d -= e[k] - q[k]
        x, z, an = [(a, -sz, 0), (sx, sz, 0), (sx, c, 90), (-sx, sz, 90), (-a, sz, 180), (-sx, -sz, 180), (-sx, -c, 270), (sx, -sz, 270)][k]
        if k % 2: w = math.radians(an) + d / r; return x + r * math.cos(w), z + r * math.sin(w)
        w = math.radians(an + 90); return x + d * math.cos(w), z + d * math.sin(w)
    n = 148; side = np.array([rim((i + .5) / n, .47, .98, .07) for i in range(n + 1)])
    m.grid(lambda u, v: np.stack([side[np.round(u * n).astype(int), 0] * (1 + .022 * np.sin(v * math.pi)), .405 + v * .185, side[np.round(u * n).astype(int), 1] * (1 + .011 * np.sin(v * math.pi))], -1), n, 4,
           lambda V: np.stack([rgb('#7f98a6') if i % 3 == 0 else rgb('#e2d8c0') for i in range(V.shape[0])])[:, None].repeat(V.shape[1], 1), CLOTH, True, flat=True)
    for y in (.41, .588): m.tube([(x, y, z) for x, z in side[::4]] + [(side[0][0], y, side[0][1])], .0075, '#d3c6a6', CLOTH, 5, solid=False)
    dip = lambda x, z: .022 * np.exp(-(x / .27) ** 2 - ((z - .1) / .62) ** 2)
    def sheet(u, v):
        x, z = (u - .5) * .97, (v - .5) * 1.98; q = 1 - .045 * np.abs(u * 2 - 1) ** 6 * np.abs(v * 2 - 1) ** 6; dx, dz = np.maximum(np.abs(x) - .405, 0), np.maximum(np.abs(z) - .915, 0); q = np.minimum(1, .078 / np.maximum(np.hypot(dx, dz), 1e-6)); x, z = np.sign(x) * (np.minimum(np.abs(x), .405) + dx * q), np.sign(z) * (np.minimum(np.abs(z), .915) + dz * q); e = np.maximum(np.abs(x) / .485, np.abs(z) / .995); w = np.clip((e - .86) / .14, 0, 1)
        return np.stack([x, .606 + .012 * (1 - e) - dip(x, z) - .028 * w ** 2 + .004 * noise(np.stack([x * 9 + z * 4, z * 5, x * 0], -1)), z], -1)
    tide = lambda c: lambda V: rgb(c) * (1 - wt * (.10 + .34 * np.exp(-((fbm(V * (3.1, 0, 3.1) + 5, 2) - .52) / .035) ** 2) + .16 * (fbm(V * (3.1, 0, 3.1) + 5, 2) > .52)))[..., None] * (1, 1 - .03 * wt, 1 - .10 * wt)          # rings where it dried
    m.grid(sheet, 22, 34, tide('#ebe5d8'), CLOTH, solid=False); point_out(m, (0, 0, 0)); m.box((.95, .16, 1.96), '#e2d8c0', CLOTH, pos=(0, .51, 0)); drop(m)
    # a pillow: thin at the hems, corners out, creased towards them, hollowed by a head
    def pillow(up):
        def f(u, v):
            a, b = u * 2 - 1, v * 2 - 1; r = np.clip((1 - np.abs(a) ** 2.6) * (1 - np.abs(b) ** 2.6), 0, 1)
            x = a * .345 * (1 - .055 * (1 - b * b)) ; z = b * .215 * (1 - .085 * (1 - a * a)); fold = np.sin((a * np.sign(b) * 1.0 + b * np.sign(a) * .4) * 15) * .006 * np.clip(np.abs(a * b) * 2.4, 0, 1) * r ** .3
            y = r ** .52 * (.075 if up else -.035) + (fold - .034 * np.exp(-((a - .1) / .42) ** 2 - ((b + .05) / .5) ** 2) if up else 0)
            return np.stack([x, .655 + y, -.735 + z], -1)
        return f
    for up in (True, False): m.grid(pillow(up), 26, 18, tide('#f0ece2'), CLOTH, solid=False); point_out(m, (0, .655, -.735))
    e = [(-1, -1), (0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0), (-1, -1)]; pts = []
    for (a0, b0), (a1, b1) in zip(e, e[1:]):
        for t in np.linspace(0, 1, 6)[:-1]: a, b = a0 + (a1 - a0) * t, b0 + (b1 - b0) * t; pts.append((a * .345 * (1 - .055 * (1 - b * b)), .655, -.735 + b * .215 * (1 - .085 * (1 - a * a))))
    m.tube(pts + pts[:1], .0042, '#d9d2c2', CLOTH, 5, solid=False)
    # a quilt, thrown back a little and hanging over the sides
    if wt: stood(m, j0, r.uniform(.07, .11))
    cols = [mix(c, '#8d8368', .26 * wt) for c in (('#77506b', '#a9606a', '#d8c39a', '#5d7a86', '#8a5a4a'), ('#37597a', '#d9ceb2', '#7f9fb2', '#a8433a', '#e4dac0'), ('#5f7a52', '#d9b65a', '#c9743f', '#e2d5b0', '#7a8f6a'), ('#9a3f38', '#e0d3b4', '#c98a4a', '#6d3f3a', '#d9b7a0'))[quilt]]; z0 = -.33
    def cloth(u, v, turn=0):
        x = (u - .5) * 1.34; w = v * 1.30 if not turn else -.21 + v * .21; z = z0 + np.abs(w); over = np.clip(np.abs(x) - .47, 0, 9); f = .017 * np.sin(z * 17 + np.sign(x) * 2) * np.clip(over / .1, 0, 1)
        y = .638 - .028 * np.exp(-(x / .285) ** 2 - (z / .59) ** 2) + .010 * noise(np.stack([x * 6, z * 6, x * 0], -1)) - over * .97 - .055 * np.clip(-(np.abs(x) - .47) / .47, -1, 0) * 0
        if not turn: y = y + .016 * np.sqrt(np.abs(np.sin(u * 8 * np.pi) * np.sin(v * 8 * np.pi))) * (over < .02)          # padded, and stitched down along the seams
        y = y - np.clip(z - .93, 0, 9) * 1.6 + (.030 * (1 - np.exp(-np.abs(w) / .008)) if turn else 0)
        return np.stack([np.sign(x) * np.minimum(np.abs(x), .50 + over * .10) + np.sign(x) * (f + turn * .016 * np.clip(over / .03, 0, 1) * (1 - np.exp(-np.abs(w) / .008))), y - .02 * (np.abs(x) > .44) * np.clip((np.abs(x) - .44) / .03, 0, 1), z + .012 * np.sin(x * 9) * np.clip(1 - np.abs(w) / .25, 0, 1)], -1)
    def patch(V):                                           # patchwork, by the square
        n0, n1 = V.shape[:2]; a, b = np.meshgrid(np.arange(n0), np.arange(n1), indexing='ij'); i, j = a // 4, b // 4; a, b = a % 4, b % 4; how = (i * 5 + j * 3 + i * j) % 6; C_ = np.stack(cols); one, two = C_[(i * 7 + j * 3 + (i * j) % 3) % 5], C_[(i * 7 + j * 3 + (i * j) % 3 + 2) % 5]
        alt = np.select([how == 1, how == 2, how == 3, how == 4], [(a + b) % 2 == 0, a % 2 == 0, (np.minimum(a, 3 - a) == 0) | (np.minimum(b, 3 - b) == 0), (a + b >= 4) | ((a + b == 3) & (a > b))], False); return np.where(alt[..., None], one * .35 + two * .65, one) * r.uniform(.93, 1.05, (n0, n1, 1))
    m.grid(cloth, 32, 32, patch, CLOTH, True, solid=False, flat=True)
    m.grid(lambda u, v: cloth(u, v ** .6, 1), 32, 9, '#cfc3a8', CLOTH, True, solid=False); point_out(m, (0, .2, .2))              # turned down at the top, its lining showing

def point_out(m, c, i=-1):
    R, t = m.stack[-1]; q = m.P[i] - m.point(c); m.N[i] = m.N[i] * np.sign((m.N[i] * q).sum(-1, keepdims=True) + 1e-9)


def book(m, rng, h, t, d=.15, c=None):
    """Spine towards +z, standing on y = 0, from x = 0 to t."""
    c = tint(rng.choice(['#6d3f3a', '#34503f', '#a57f3c', '#3d566b', '#8c7a58', '#59384f', '#2f3a40', '#a05a42']), rng, .8, 1.15) if c is None else tint(c, rng, .93, 1.07)
    m.box((t - .006, h - .010, d - .008), '#dccfae', PLAIN, 0, pos=(t / 2, h / 2, -.004), solid=False)
    for x in (.0015, t - .0015): m.box((.003, h, d), c, CLOTH, 0, pos=(x, h / 2, 0), solid=False)
    a = np.linspace(0, math.pi, 6); p = np.stack([t / 2 - t / 2 * np.cos(a), a * 0, d / 2 + .007 * np.sin(a)], 1)
    for i in range(5):
        n = [(-math.cos(a[j]), 0, math.sin(a[j])) for j in (i, i + 1, i + 1, i)]; q = [p[i], p[i + 1], p[i + 1] + (0, h, 0), p[i] + (0, h, 0)]
        m.tris([[q[0], q[1], q[2]], [q[0], q[2], q[3]]], [[n[0], n[1], n[2]], [n[0], n[2], n[3]]], c, CLOTH, solid=False)
    if t > .018:
        for y in (.18, .78): m.box((t * .96, .004, .003), BRASS, METAL, 0, pos=(t / 2, h * y, d / 2 + .0055), solid=False)
def wrap(m, r, y=0.0, a=0.0):
    """Bend the last piece, made flat in the xy plane, round a jar of radius r, its middle at angle a from +z."""
    R, t = m.stack[-1]; s = R[:, 0] @ R[:, 0]; q = (m.P[-1] - t) @ R / s; g = q[..., 0] / r + a; m.P[-1] = np.stack([(r + q[..., 2]) * np.sin(g), q[..., 1] + y, (r + q[..., 2]) * np.cos(g)], -1) @ R.T + t; m.N[-1] = norm(np.stack([np.sin(g), g * 0, np.cos(g)], -1) @ R.T)

def onto(m, R, a, i=-1, j=None):
    """Bend what was drawn flat in the xy plane round a body whose radius at height y is R(y), its middle at angle a from +z."""
    for i in (range(j, len(m.P)) if j is not None else (i,)):
        M, t = m.stack[-1]; s = M[:, 0] @ M[:, 0]; q = (m.P[i] - t) @ M / s; r = np.asarray(R(q[..., 1])); g = q[..., 0] / r + a; m.P[i] = np.stack([(r + q[..., 2]) * np.sin(g), q[..., 1], (r + q[..., 2]) * np.cos(g)], -1) @ M.T + t; m.N[i] = norm(np.stack([np.sin(g), g * 0, np.cos(g)], -1) @ M.T)
def band_(m, r, y0, y1, half, c, z=.0006, n=6, kind=PLAIN): m.grid(lambda u, v: np.stack([(r + z) * np.sin((u - .5) * 2 * half), y0 + (y1 - y0) * v, (r + z) * np.cos((u - .5) * 2 * half)], -1), n, 1, c, kind, solid=False)          # a label

def chip(m, R, a, y, q, rng):
    """Where enamel was knocked off: a pale ragged rim of ground coat, black iron, a little rust that ran."""
    j = len(m.P); g = own(rng); blot(m, 0, y, q * 1.16, .0004, '#b9b09c', g, 17, 0, .16); blot(m, q * .04, y, q, .0010, '#23262a', g, 17, 1, .18); stroke(m, [(q * .1, y - q * .6), (q * .14, y - q * 2.1)], q * .5, .0010, '#7a4a2c'); onto(m, R, a, j=j)

def label(m, R, half, ys, rows, pal, out=.0011):
    """Paper round a jar of radius R(y), print and all in one skin: laid over one another, sheets this thin tear apart when seen from further off. rows: from the bottom, a letter for each square."""
    n = len(rows[0]); a = np.linspace(-half, half, n + 1); P, N, C_ = [], [], []; V = np.array([[(( R(y) + out) * Sn(q), y, (R(y) + out) * C(q)) for q in a] for y in ys]); D = np.array([(Sn(q), 0, C(q)) for q in a])
    for j, row in enumerate(rows):
        for i, ch in enumerate(row): p, q, r_, s = V[j, i], V[j, i + 1], V[j + 1, i + 1], V[j + 1, i]; P += [[p, q, r_], [p, r_, s]]; N += [[D[i], D[i + 1], D[i + 1]], [D[i], D[i + 1], D[i]]]; C_ += [[pal[ch]] * 3] * 2
    m.tris(P, N, np.array(C_, float), PLAIN, solid=False)

def balsam(m, rng, s=1.0, look=2):
    """Elder Balsam: green glass, a cork, and the label from the wall. look: 2 close to, 1 in a rank, 0 behind the others."""
    with m.at(scale=s):
        g = tint('#2f6148', rng, .85, 1.2); seg = (6, 16, 22)[look]; r = .031
        m.lathe([(.029, 0), (.031, .003), (.031, .098), (.025, .115), (.0115, .126), (.0105, .150), (.0140, .152), (.0140, .160), (.0090, .160)] if look else [(.031, 0), (.031, .10), (.011, .127), (.012, .160), (0, .160)], g, GLASS, seg, solid=False)
        m.lathe([(.0095, .160), (.0105, .171), (0, .172)], '#b08a5a', PLAIN, 8 if look < 2 else 12, solid=False)
        if not look: return
        pal = dict(p=tint('#ecdcb4', rng, .86, 1.03), r=rgb('#9c3b2a'), g=rgb('#2f5a43')); ys = (.022, .0235, .0265, .034, .043, .052, .060, .0645, .0665, .0710, .0775, .0805, .082); plain_ = 'p' * 12, 'r' * 12, 'p' * 12
        label(m, lambda y: r, 1.15, ys, [*plain_, *(('pppppggppppp', 'pppppggppppp', 'p' * 12, 'pprrprrrprpp', 'p' * 12, 'ppprrrprrppp') if look == 1 else ('p' * 12,) * 6), *plain_], pal)
        if look == 1: return
        z = .0021
        for x, w, y0, y1 in ((0, .0021, .030, .044), (0, .0052, .0375, .0405)): m.quad((x - w, y0, z), (x + w, y0, z), (x + w, y1, z), (x - w, y1, z), '#2f5a43', PLAIN, solid=False); wrap(m, r)
        for x, y in ((.011, .034), (.0145, .038), (.016, .033), (-.011, .034), (-.0145, .038), (-.016, .033)): m.tris([[(x, y, z), (x + .002 * C(a), y + .002 * Sn(a), z), (x + .002 * C(a + 1.05), y + .002 * Sn(a + 1.05), z)] for a in np.arange(6) * TAU / 6], np.tile((0., 0., 1.), (6, 3, 1)), '#3a2440', PLAIN, solid=False); wrap(m, r)
        ink = lambda V: np.ones(V.shape) * rgb('#9c3b2a'); lettered(m, 'ELDER', 0, .0640, .0100, ink, z); wrap(m, r); lettered(m, 'BALSAM', 0, .0505, .0100, ink, z); wrap(m, r)

def albarello(m, rng, s=1.0, look=1, tone=0):
    """A chemist's pottery jar, waisted so you can get your fingers round it: white glaze, blue bands, its name on a scroll."""
    with m.at(scale=s):
        seg = (6, 18, 24)[look]; c = tint(('#ece6d6', '#e3dcc6')[tone % 2], rng, .92, 1.02); b = '#35597c'
        m.lathe([(0, .002), (.036, 0), (.040, .005), (.040, .012), (.0345, .021), (.0330, .060), (.0345, .098), (.040, .107), (.040, .113), (.031, .118), (.031, .124)] if look else [(.037, 0), (.0345, .098), (.040, .110), (.031, .124)], c, METAL, seg, solid=False, crease=50)
        m.lathe([(.0345, .123), (.0350, .129), (.030, .134), (.012, .139), (0, .139)], '#c9b27c' if tone < 2 else c, PLAIN, seg, solid=False)
        if not look: return
        m.lathe([(.0072, .1385), (.0095, .146), (0, .150)], '#a88a55' if tone < 2 else b, PLAIN, 6 * look, solid=False)
        for y in (.0085, .1100): m.lathe([(.0406, y - .0014), (.0406, y + .0014)], b, METAL, seg, solid=False)
        w = ('kkpkkkkpkk', 'kkkkpkkpkk', 'kpkkkkkkpk')[int(rng.integers(3))]; label(m, lambda y: np.interp(y, [.021, .060, .098], [.0345, .0330, .0345]), 1.05, (.0445, .0461, .0540, .0563, .0600, .0665, .0760, .0776), ('b' * 12, 'p' * 12, 'pppbbbbbbppp', 'p' * 12, f'p{w}p', 'p' * 12, 'b' * 12), dict(b=rgb(b), p=rgb('#f3ecd6'), k=rgb('#3a3230')), .0012)
        for a in (-1, 1): m.tris([[(a * .035, .044, .0012), (a * .044, .040, .0004), (a * .040, .061, .0008)], [(a * .044, .040, .0004), (a * .046, .078, .0004), (a * .040, .061, .0008)], [(a * .035, .078, .0012), (a * .040, .061, .0008), (a * .046, .078, .0004)]], np.tile((0., 0., 1.), (3, 3, 1)), b, METAL, solid=False); wrap(m, .0334)

def drug(m, rng, s=1.0, look=1, c='#6b4423'):
    """Brown glass with a ground stopper and a square paper label."""
    with m.at(scale=s):
        seg = (6, 16, 20)[look]; g = tint(c, rng, .8, 1.15)
        m.lathe([(0, .002), (.033, 0), (.036, .004), (.036, .085), (.031, .099), (.016, .108), (.0145, .120), (.019, .122), (.019, .126), (.012, .126)] if look else [(.036, 0), (.036, .087), (.016, .108), (.018, .126)], g, GLASS, seg, solid=False)
        m.lathe([(.013, .125), (.010, .131), (.018, .138), (.016, .146), (0, .149)], g * 1.25, GLASS, seg - 2, solid=False)
        if look: w = ('kkkpkkkkpk', 'kkkkkpkkkp', 'kpkkkkkpkk')[int(rng.integers(3))]; label(m, lambda y: .036, .80, (.024, .0335, .036, .041, .0435, .050, .061, .0660, .0672, .072), ('p' * 12, 'pppprrrrpppp', 'p' * 12, 'ppkkkpkkkkpp', 'p' * 12, f'p{w}p', 'p' * 12, 'prrrrrrrrrrp', 'p' * 12), dict(p=tint('#e9dfc2', rng, .85, 1.03), r=rgb('#a8433a'), k=rgb('#3a3230')))

def rank(m, rng, fn, x0, x1, y, z, pitch, s=1.0, gap=None, back=True, **k):
    """Shoulder to shoulder along a shelf, one missing and the ring it stood in left in the silt."""
    n = int((x1 - x0) / pitch); a = x0 + (x1 - x0 - (n - 1) * pitch) / 2
    for i in range(n):
        x = a + i * pitch
        if i != gap:
            with m.at((x + rng.normal(0, .0015), y, z + rng.normal(0, .003)), yaw=rng.normal(0, 7)): fn(m, rng, s, 1, **k)
        elif gap is not None:                                  # nothing under where it was
            r = .034 * s; q = rng.uniform(.45, 1.1, 21); q[-1] = q[0]
            m.grid(lambda u, v: (lambda t, w: np.stack([x + (r + w) * np.cos(t), y + .0035 * (1 - v ** 2) - .001, z + (r + w) * np.sin(t)], -1))(-u * TAU, v * pitch * .75 * np.interp(u, np.linspace(0, 1, 21), q)), 20, 3, lambda V: rgb(MUD) * (.75 + .35 * noise(V * 90))[..., None], PLAIN, solid=False)
        if back and i % 1 == 0 and rng.random() < .86:
            with m.at((x + pitch * .5 * (i < n - 1), y, z - .066 * s - .004), yaw=rng.uniform(0, 360)): fn(m, rng, s, 0, **k)

def toppled(m, rng, fn, x0, x1, y, zf, zb, s=1.0, n=7, bed=True, **k):
    """What the bottom shelf came to: some down, some leaning, all of it in the silt."""
    for i in range(n):
        x = x0 + (i + .5) * (x1 - x0) / n; down = rng.random() < .72; sg = rng.choice([-1, 1])
        with m.at((x, y + (.034 * s if down else -.004), rng.uniform(zb + .07, zf - .05)), yaw=rng.uniform(-50, 50) if (x1 - x0) / n > .19 * s else 90 * sg + rng.uniform(-38, 38)):
            with m.at(roll=sg * (87 + rng.normal(0, 3)) if down else sg * rng.uniform(4, 16), pos=(sg * .07 * s * down, 0, 0)):
                with m.at(yaw=rng.uniform(-60, 60)): fn(m, rng, s, 1, **k)
    w = (x1 - x0) / 2
    for i in range(2 * bed): silt(m, x0 + i * w, zb, x0 + (i + 1) * w, zf, rng, .036, 'b' + 'lr'[i], 11, .20, y=y)

def crock(m, rng, h=.26, name='FLOUR', c='#ad9a7c'):
    """Salt-glazed stoneware with a wooden lid: grey-buff, brown at the foot, its name in cobalt."""
    r = h * .42; seg = 20; b = '#2c4a78'
    m.lathe([(0, 0), (r * .88, 0), (r * .93, .006), (r * .99, h * .22), (r, h * .60), (r * .96, h * .80), (r * .86, h * .90), (r * .84, h * .93), (r * .92, h * .95), (r * .93, h * .985), (r * .88, h), (r * .80, h * .99)], c, METAL, seg, solid=False, crease=50); q = local(m, -1)[..., 1:2] / h; m.C[-1] = m.C[-1] * (1 - .42 * np.exp(-(q / .10) ** 2)) * (.90 + .20 * noise(m.P[-1] * 40)[..., None])
    for y in (.745, .775): m.lathe([(r * (1.004 - .2 * (y - .6 + e)), h * (y + e)) for e in (-.007, .007)], b, METAL, seg, solid=False)
    H = min(h * .20, r * 1.55 / max(len(name), 2)); lettered(m, name, 0, h * .40, H, lambda V: np.ones(V.shape) * rgb(b) * (.8 + .5 * noise(V * 60))[..., None], .0012, thick=1.15); wrap(m, r)
    for s in (-1, 1): rod(m, [(s * r * .95, h * .70, -r * .30), (s * (r + h * .055), h * .715, -r * .20), (s * (r + h * .055), h * .715, r * .20), (s * r * .95, h * .70, r * .30)], h * .028, tint(c, rng, .85, .95), seg=7, n=3)          # ears to lift it by
    with m.at((0, h * .99, 0), roll=rng.normal(0, 1.2)): m.lathe([(r * .95, 0), (r * .97, .004), (r * .97, .013), (r * .93, .017), (0, .017)], PINE, WOOD, seg, solid=False); m.box((r * 1.1, .018, .026), OAK, WOOD, .004, pos=(0, .024, 0), solid=False, fine=True)

def tinplate(m, rng, L=.28, W=.12, h=.075, j=.6):
    """A bread tin: folded tinplate, wider at the top, a wire rolled into its rim, black with baking."""
    k = len(m.P); t = .92; o = [(L / 2 * a, W / 2 * b) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]; c = '#4b4c4a'
    for s, d in ((1, 0), (-1, .0015)):
        for i in range(4): a, b = np.array(o[i]), np.array(o[(i + 1) % 4]); e = lambda p, y: (p[0] * (t if y < .01 else 1) - math.copysign(d, p[0]), y + d * (y < .01), p[1] * (t if y < .01 else 1) - math.copysign(d, p[1])); n = np.array([a[0] + b[0], 0, a[1] + b[1]]) * s; m.quad(e(a, 0), e(b, 0), e(b, h), e(a, h), c if s > 0 else '#3a3b3a', METAL, norm(n), solid=False)
        m.quad(*[(p[0] * t, d, p[1] * t) for p in o], '#3a3b3a', METAL, (0, float(-s), 0), solid=False)
    m.tube([(p[0], h, p[1]) for p in o + o[:2]], .0028, IRONL, METAL, 5, solid=False); rusty(m, k, j, 30)

def proving(m, rng, r=.115, h=.075, inside=True):
    """A basket dough proves in: one long cane wound up in rings, flour in every groove."""
    c = np.asarray(rgb('#cdb07a')) * rng.uniform(.9, 1.06); K = 6; seg = 20; y = lambda k: .004 + h * k / K; R = lambda k: r * (.66 + .34 * (k / K) ** .7)
    pr_ = lambda s: [p for k in range(K) for p in ((R(k) + s * .001, y(k)), (R(k + .5) + s * .0065, y(k + .5)))] + [(R(K) + s * .001, y(K))]
    for s, d in ((1, 1.), (-1, .92))[:1 + inside]:
        m.lathe(pr_(s), c * d, CLOTH, seg, solid=False, crease=20, flip=s < 0); q = local(m, -1); f = np.abs(((q[..., 1] - .004) / h * K) % 1 - .5) * 2; a = m.C[-1] * (1 - .45 * f ** 2)[..., None]; w = (np.clip(noise(q * 38) * 1.7 - .35, 0, 1) * (.30 + .6 * (f > .5)) * (s < 0 or .4))[..., None]; m.C[-1] = a * (1 - w) + rgb('#efe8d8') * w
    if inside: m.lathe([(R(0), .006), (0, .006)], c * .8, CLOTH, seg, solid=False, flip=False)

def carcass(m, rng, W, H, D, side, board, back, ys):
    """A bookcase: two sides, boards let into them, a boarded back, a cornice and a cut foot."""
    for s in (-1, 1): plank(m, (.032, H - .03, D), side, (s * (W / 2 - .016), H / 2 - .015, 0), rng, .005, 0)
    for i in range(8): plank(m, (W / 8 - .003, H - .06, .012), back, (-W / 2 + (i + .5) * W / 8, H / 2 + .02, -D / 2 + .004), rng, .003, 0, solid=False)
    m.box((W, H, .03), WOODD, WOOD, pos=(0, H / 2, -D / 2)); drop(m)
    m.box((W - .03, H - .05, .004), '#2a2019', WOOD, 0, pos=(0, H / 2, -D / 2 - .005), solid=False)          # behind the boards, or the wall shines through between them
    for y in ys: plank(m, (W - .064, .024, D - .02), board, (0, y - .012, .004), rng, .005, 0); m.box((W - .064, .022, .010), side, WOOD, 0, pos=(0, y - .012, D / 2 - .003), solid=False)
    plank(m, (W, .024, D), side, (0, H - .03, 0), rng, .005, 0)
    for k, (h, o) in enumerate(((.022, .012), (.018, .026), (.02, .040))): m.box((W + o * 2, h, D + o), side, WOOD, .005, pos=(0, H - .02 + k * .019, o * .5), fine=True, solid=False)      # cornice, flat at the back to stand against a wall
    foot = lambda u, v: np.stack([(u - .5) * (W - .06), .10 * v + (1 - v) * (.022 + .055 * np.sin(np.clip((u - .12) / .76, 0, 1) * math.pi) ** .7), u * 0 + D / 2 - .006], -1); m.grid(foot, 24, 1, side, WOOD, True, solid=False)

def jar(m, rng, big=1.0):
    k = int(rng.integers(3)); c = rng.choice(['#c7cdb4', '#b9d0cf', '#d9c08c', '#86a7a0', '#b98a5a']); s = big * rng.uniform(.85, 1.15)
    with m.at(scale=s, yaw=rng.uniform(-30, 30)):
        if k == 0:                                            # chemist's jar with a label
            m.lathe([(0, 0), (.040, 0), (.046, .006), (.046, .115), (.040, .128), (.033, .134), (.033, .142)], c, GLASS, 22, solid=False); turned(m, [(.036, .142), (.036, .150), (.026, .156), (.010, .160), (.014, .172), (.009, .182), (0, .184)], CREAM, 12, PLAIN, False)
            m.grid(lambda u, v: np.stack([.0472 * np.sin((u - .5) * 1.5), .04 + .05 * v, .0472 * np.cos((u - .5) * 1.5)], -1), 5, 1, '#efe4c8', PLAIN, solid=False); m.grid(lambda u, v: np.stack([.0478 * np.sin((u - .5) * 1.0), .061 + .006 * v, .0478 * np.cos((u - .5) * 1.0)], -1), 4, 1, INK, PLAIN, solid=False)
        elif k == 1: m.lathe([(0, 0), (.030, 0), (.034, .006), (.034, .11), (.028, .13), (.012, .145), (.012, .17), (.016, .172), (.016, .18), (.012, .181)], rng.choice(['#50745c', '#6b4a2c', '#4b6f86']), GLASS, 12, solid=False); turned(m, [(.010, .178), (.012, .19), (0, .192)], '#a88159', 8, solid=False)
        else: m.lathe([(0, 0), (.042, 0), (.058, .03), (.062, .07), (.052, .11), (.036, .125), (.042, .14), (.036, .14), (.031, .125), (.046, .108), (.054, .07), (.050, .034), (.034, .012), (0, .010)], rng.choice(['#b9694a', '#c9bfa4', '#6f8f98']), PLAIN, 16, solid=False); m.lathe([(.0625, .062), (.0625, .068)], CREAM, PLAIN, 16, solid=False)

def shelf(m, rng, books=.6, W=1.4, H=2.0, D=.30, goods=None):
    """goods: books, jars, balsam, drugs or bakery; left out, books where there are many and a chemist's stock where there are few."""
    r = own(rng); wt = wet(m); goods = goods or ('books' if books > .3 else r.choice(['jars', 'balsam', 'drugs'])); ys = (.12, .59, 1.06, 1.53); j0 = len(m.P); e = W / 2 - .04; zf, zb = D / 2 - .012, -D / 2 + .012
    carcass(m, r, W, H, D, *dict(books=(WALNUT, '#5e4030', '#3b281d'), bakery=(PINE, PINE, '#9a7a50')).get(goods, ('#55705f', OAK, '#3c4a40')), ys)
    if wt: stood(m, j0, r.uniform(.10, .115))
    gap = lambda n: int(r.integers(n // 4, 3 * n // 4))
    if goods == 'jars': rank(m, r, albarello, -e, e, 1.53, .055, .083, .98, None if not wt else gap(15)); rank(m, r, albarello, -e, e, 1.06, .050, .106, 1.26, gap(12) if wt else None, tone=1); rank(m, r, drug, -e, e, .59, .050, .100, 1.28, None, c='#3f5f7f')
    elif goods == 'balsam': rank(m, r, balsam, -e, e, 1.53, .060, .0675, 1.0, None); rank(m, r, balsam, -e, e, 1.06, .060, .0675, 1.0, gap(19) if wt else None); rank(m, r, balsam, -e, .10, .59, .060, .0675, 1.0, None); rank(m, r, albarello, .14, e, .59, .045, .112, 1.32, None, back=False, tone=2)
    elif goods == 'drugs': rank(m, r, drug, -e, e, 1.53, .062, .078, .98, gap(16) if wt else None); rank(m, r, drug, -e, e, 1.06, .058, .096, 1.22, None, c='#2f5a4a'); rank(m, r, albarello, -e, e, .59, .045, .125, 1.50, gap(10) if wt else None, back=False)
    elif goods == 'bakery':
        x = -e + .005
        for h, n in ((.300, 'FLOUR'), (.262, 'RYE'), (.226, 'BARLEY'), (.192, 'SALT'), (.160, 'YEAST')):
            with m.at((x + h * .475, .59, .015), yaw=r.normal(0, 5)): crock(m, r, h, n)
            x += h * .95 + .012
        for i in range(5):                                     # tins, one in another
            with m.at((-.44 + r.normal(0, .0005), 1.062 + i * .024, .02), yaw=r.normal(0, .12)): tinplate(m, r, .32, .135, .085, -.05 + .25 * wt)
        for i in range(3):
            with m.at((-.02 + r.normal(0, .0005), 1.062 + i * .024, .02), yaw=r.normal(0, .12)): tinplate(m, r, .24, .115, .075, -.05 + .25 * wt)
        k = len(m.P)
        with m.at((.235, 1.062 + .062, -.03), roll=8, yaw=90, pitch=0):
            with m.at(roll=90 - 10): tinplate(m, r, .24, .115, .075, .3)
        up = 1.0605 - min(local(m, i)[..., 1].min() for i in range(k, len(m.P)))          # on end, and standing on the shelf
        for i in range(k, len(m.P)): m.P[i] = m.P[i] + m.stack[-1][0][:, 1] * up
        for x in (.36, .52):
            with m.at((x, 1.06, .02)): tin(m, r)
        for i in range(5):
            with m.at((-.46 + r.normal(0, .004), 1.532 + i * .026, .015), roll=r.normal(0, 1.5), pitch=r.normal(0, 1.5), yaw=r.uniform(0, 360)): proving(m, r, .128, inside=i == 4)
        for i in range(3):
            with m.at((-.17 + r.normal(0, .004), 1.532 + i * .024, .015), roll=r.normal(0, 1.5), yaw=r.uniform(0, 360)): proving(m, r, .110, .065, inside=i == 2)
        with m.at((.12, 1.53 + .121, -.02), pitch=70, yaw=6): proving(m, r, .128)
        for i in range(6): m.box((.26 - .008 * (i % 2), .020, .19 - .006 * (i % 3)), tint(r.choice(['#e9e0cc', '#dcd2bb', '#e4d9c0']), r, .94, 1.03), CLOTH, .008, pos=(.42 + r.normal(0, .003), 1.541 + i * .0195, .01 + r.normal(0, .003)), solid=False, fine=True)          # flour cloths, folded
        toppled(m, r, drug, .02, e, .12, zf, zb, 1.2, 3, bed=False) if wt else None
        with m.at((-.38, .12, .0), yaw=14, roll=0): crock(m, r, .30, 'OATS')
        if wt: silt(m, -e, zb, .06, zf, r, .05, 'bl', 13, .16, y=.12); silt(m, .06, zb, e, zf, r, .036, 'br', 11, .20, y=.12)
    if goods in ('jars', 'balsam', 'drugs'): toppled(m, r, dict(jars=albarello, balsam=balsam, drugs=drug)[goods], -e, e, .12, zf, zb, 1.2, 7) if wt else rank(m, r, dict(jars=drug, balsam=albarello, drugs=drug)[goods], -e, e, .12, .05, .11, 1.4)
    if goods != 'books': return
    for y in ys:
        low = wt and y < .2; x = -W / 2 + .036; end = W / 2 - .036
        if low:                                              # they drank, burst their covers and went over like cards
            a = 3.
            while x < end - .16:
                h, t = r.uniform(.18, .25), r.uniform(.030, .060)
                with m.at((x + h * math.sin(math.radians(a)), y + t * .0, D / 2 - .10 - r.uniform(0, .03)), roll=a, yaw=r.normal(0, 3)): book(m, r, h, t, c=r.choice(['#5b4a3c', '#4d5148', '#6b5a44', '#54423f']))
                x += t / max(.35, C(math.radians(a))) + .002; a = min(a + r.uniform(2, 12), 63)
            w = W / 2 - .034; [silt(m, -w + i * w, zb, i * w, zf, r, .045, 'b' + 'lr'[i], 12, .24, y=y) for i in (0, 1)]; continue
        while x < end - .05:
            if r.random() < books + .15:                      # a run of books, the last one leaning; now and then a set
                k = int(r.integers(4, 10)); set_ = (r.uniform(.21, .27), r.uniform(.026, .036), r.choice(['#6d3f3a', '#34503f', '#3d566b', '#8a6a34'])) if r.random() < .3 else None
                for j in range(k):
                    h, t = (set_[0], set_[1]) if set_ else (r.uniform(.17, .28), r.uniform(.016, .042))
                    if x + t > end: break
                    with m.at((x, y, D / 2 - .10 - (r.uniform(0, .02) if not set_ else .004))): book(m, r, h, t, c=set_ and set_[2])
                    x += t + .001
                h, t = r.uniform(.18, .25), .024; a = r.uniform(9, 17)
                if x < end - .09 and r.random() < .75:
                    with m.at((x + h * math.sin(math.radians(a)) + .001, y, D / 2 - .10), roll=a): book(m, r, h, t)
                    x += h * math.sin(math.radians(a)) + t + .01
                x += r.uniform(.004, .07)
            elif x < end - .27 and r.random() < .6:            # some put down flat
                w = r.uniform(.21, .25); q = 0
                for j in range(int(r.integers(2, 5))):
                    t = r.uniform(.022, .042)
                    with m.at((x + w / 2, y + q, D / 2 - .10), yaw=r.normal(0, 4)): bookflat(m, r, w - j * .008, t)
                    q += t + .001
                x += w + .012
            elif x < end - .13:
                with m.at((x + .06, y, .03)): jar(m, r)
                x += .135
            else: break


def panel(m, w, h, color, pos, rng, yaw=0, frame=.06, th=.02, back=None):
    """Frame and fielded panel, facing +z. back: a colour, if you can get behind it."""
    with m.at(pos, yaw=yaw):
        for s in (-1, 1): plank(m, (frame, h, th), color, (s * (w / 2 - frame / 2), 0, th / 2), rng, .004, 0, solid=False); plank(m, (w - 2 * frame, frame, th), color, (0, s * (h / 2 - frame / 2), th / 2), rng, .004, 0, solid=False)
        iw, ih = w - 2 * frame, h - 2 * frame; o, i, z0, z1 = (iw / 2, ih / 2), (iw / 2 - .035, ih / 2 - .035), .003, .013; c = tint(color, rng)
        P = lambda q, z: [(-q[0], -q[1], z), (q[0], -q[1], z), (q[0], q[1], z), (-q[0], q[1], z)]; a, b = P(o, z0), P(i, z1)
        for k in range(4): m.quad(a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k], c, WOOD, solid=False)
        m.quad(*b, c, WOOD, (0, 0, 1), solid=False)
        if back is not None: m.quad(*P((iw / 2 + .004, ih / 2 + .004), .001)[::-1], back, WOOD, (0, 0, -1), solid=False)

def posy(m, x, y, z, s, rng, red='#b5523f'):
    """What a country painter puts on a door panel: a jug of tulips, in five colours and one go. About s tall."""
    def blob(cx, cy, a, b, ang, c, dz, n=8, tip=0.): t = np.arange(n + 1) * TAU / n; px, py = a * np.cos(t) * (1 - tip * (np.sin(t) > .5)), b * np.sin(t); q = math.radians(ang); X, Yy = x + s * (cx + px * C(q) - py * Sn(q)), y + s * (cy + px * Sn(q) + py * C(q)); o = (x + s * cx, y + s * cy, z + dz); m.tris([[o, (X[i], Yy[i], z + dz), (X[i + 1], Yy[i + 1], z + dz)] for i in range(n)], np.tile((0., 0., 1.), (n, 3, 1)), tint(c, rng, .9, 1.08), PLAIN, solid=False)
    leafc, cream, blue = '#4d6b45', '#e8dcb8', '#4a6c88'
    for q, cx, cy in ((0, 0, .20), (28, .13, .10), (-28, -.13, .10)): blob(cx, cy, .011, .20, -q, leafc, .0004)
    for cx, cy, q in ((.10, -.02, -52), (-.10, -.02, 52), (.06, .16, -30), (-.06, .16, 30), (.22, .03, -80), (-.22, .03, 80)): blob(cx, cy, .030, .105, q, leafc, .0007)
    blob(0, -.30, .125, .135, 0, cream, .0010, 12); m.quad(*[(x + s * a, y + s * b, z + .0010) for a, b in ((-.075, -.20), (.075, -.20), (.095, -.115), (-.095, -.115))], cream, PLAIN, (0, 0, 1), solid=False); m.quad(*[(x + s * a, y + s * b, z + .0010) for a, b in ((-.09, -.46), (.09, -.46), (.06, -.41), (-.06, -.41))], cream, PLAIN, (0, 0, 1), solid=False)
    for a in (-.06, 0, .06): blob(a, -.30, .018, .05, 0, blue, .0014, 6)
    for q, cx, cy, k in ((0, 0, .41, 1.), (30, .235, .27, .82), (-30, -.235, .27, .82)):
        for e, c, dz in ((-20, red, .0010), (20, red, .0010), (0, cream, .0014)): blob(cx, cy, .048 * k * (1 if e else .6), .105 * k * (1 if e else .75), -q + e, c, dz)

def counter(m, rng, color=None, W=2.6, D=.55, H=.945, top=None, keeps='jars'):
    """A shop counter: panelled front and ends, its top worn down where the money crossed it, a brass yard let into the edge. Open behind, on two shelves."""
    r = own(rng); wt = wet(m); j0 = len(m.P); color = color or r.choice([GREEN, '#8a4b3d', '#4f7488']); top = top or r.choice([PINE, OAK]); n = 4; bw = D * 1.24 / n
    for i in range(n - 1): plank(m, (W + .16, .034, bw - .002), top, (0, H + .0, -D * .62 + (i + .5) * bw), r, .007, .05, solid=False)
    z0, z1, L = D * .62 - bw + .001, D * .62, W + .16; dip = lambda x: .016 * np.exp(-((x + .30) / .30) ** 2) + .010 * np.exp(-((x - .55) / .22) ** 2) + .002 * noise(np.stack([x * 7, x * 0, x * 0], -1))          # elbows and pennies
    def edge(u, v):
        x = (u - .5) * L; q = np.array([(z0, .017, 0), (z1 - .075, .017, 0), (z1 - .036, .0155, .35), (z1 - .010, .012, .85), (z1, .003, 1), (z1, -.010, .6), (z1 - .004, -.017, .3), (z0, -.017, 0)])[np.round(v * 7).astype(int)]; d = dip(x); return np.stack([x, H + q[..., 1] - d * q[..., 2] * .8, q[..., 0] - d * q[..., 2] * .55], -1)
    m.grid(edge, 26, 7, lambda V: tint(top, r, .99, 1.01) * (1 + .30 * (dip(V[..., 0]) / .016) * (V[..., 2] > z1 - .08))[..., None], WOOD, solid=False); point_out(m, (0, H, (z0 + z1) / 2))
    for s in (-1, 1): m.box((.004, .0335, bw - .003), top, WOOD, 0, pos=(s * (L / 2 - .002), H, (z0 + z1) / 2), solid=False)
    m.box((.92, .0016, .016), BRASS, METAL, 0, pos=(.62, H + .0172, z0 - .030), solid=False); [m.quad(*[(.62 - .46 + .92 * k / 36 + a, H + .0183, z0 - .030 + b) for a, b in ((-.0011, .008), (.0011, .008), (.0011, .008 - e), (-.0011, .008 - e))], '#2a2119', PLAIN, (0, 1, 0), solid=False) for k in range(1, 36) for e in ((.016 if k % 12 == 0 else .011 if k % 3 == 0 else .006),)]
    m.box((W + .16, .036, D * 1.24), WOODL, WOOD, pos=(0, H, 0)); drop(m)
    m.box((W, H, D), GREEN, WOOD, pos=(0, H / 2, 0)); drop(m)
    k = 4; w = W / k; dark = mix(color, '#2a2119', .45)
    for i in range(k): panel(m, w, H - .12, color, (-W / 2 + (i + .5) * w, .10 + (H - .12) / 2, D / 2 - .02), r)
    for s in (-1, 1): panel(m, D - .02, H - .12, color, (s * (W / 2 - .02), .10 + (H - .12) / 2, 0), r, 90 * s, back=dark)
    for s in (-1, 1): m.box((.020, H - .13, .05), dark, WOOD, 0, pos=(s * (W / 2 - .030), .10 + (H - .12) / 2, -D / 2 + .036), solid=False)          # the ends seen from inside
    m.box((W - .02, .10, D - .06), DARK, WOOD, .006, pos=(0, .05, -.01), solid=False); m.box((W + .02, .03, D + .02), color, WOOD, .008, pos=(0, .105, 0), fine=True, solid=False)
    m.box((W + .06, .028, D + .06), color, WOOD, .009, pos=(0, H - .032, 0), fine=True, solid=False)
    for y in (.12, .50): m.box((W - .06, .022, D - .06), WOODC, WOOD, .004, pos=(0, y + .02, -.02), solid=False)
    m.box((W - .05, H - .14, .012), WOODD, WOOD, 0, pos=(0, H / 2 + .04, D / 2 - .03), solid=False)
    for x in (-W / 6, W / 6): m.box((.022, H - .12, D - .06), WOODC, WOOD, .004, pos=(x, H / 2 + .04, -.02), solid=False)
    for i in range(3):                                        # a till drawer, one that jammed
        x = (i - 1) * W / 3; o = r.uniform(.03, .10) if wt and i == int(r.integers(3)) else .004
        with m.at((x, H - .110, -D / 2 + .010 - o), yaw=180 + (r.normal(0, 2.2) if o > .01 else 0)): m.box((W / 3 - .060, .105, .020), OAK, WOOD, .005, fine=True, solid=False); m.box((W / 3 - .09, .085, .19), WOODC, WOOD, 0, pos=(0, 0, -.10), solid=False); m.box((.09, .012, .016), BRASS, METAL, .003, pos=(0, .012, .016), solid=False, fine=True)
    for i in (0, 1, 2, 4, 5):                                # jars; or a baker's crocks and what's left of the day's loaves; or a school's books
        with m.at(((i % 3 - 1) * W / 3 + r.uniform(-.28, .28) * (keeps == 'jars'), (.151, .531)[i // 3], r.uniform(-.16, .02) * (1 if keeps == 'jars' else .5)), yaw=180):
            if keeps == 'jars': jar(m, r, 1.2)
            elif keeps == 'bread' and i < 3: crock(m, r, (.262, .226, .192)[i], ('RYE', 'BARLEY', 'SALT')[i])
            elif keeps == 'bread': basket(m, r, .19, .10); [(m.at((q * .085, .050, .02 * q), yaw=70 * q).__enter__(), loaf(m, r, .20), m.stack.pop()) for q in (-1, 1)]
            else: [(m.at((q * .004, k * .032, 0), yaw=q * 5 + 90 * (i == 1)).__enter__(), bookflat(m, r, .23, .030, .16), m.stack.pop()) for k, q in enumerate(r.integers(-2, 3, int(r.integers(2, 6))))]
    for i in range(4): m.box((.30, .012, .21), tint('#cdbf9c', r, .85, 1.05), PLAIN, 0, pos=(-W / 3 + .12 + r.normal(0, .004), .537 + i * .0125, -.06 + r.normal(0, .004)), solid=False)          # paper for wrapping, and string
    with m.at((W / 3 - .30, .531 + .035, -.10)): m.ball(.040, '#c2a873', CLOTH, squash=.88, seg=12, rings=8, solid=False)
    if wt: stood(m, j0, r.uniform(.09, .10)); [silt(m, x0, -D / 2 + .03, x0 + W / 3 - .04, D / 2 - .034, r, .040, 'f' + q, 9, .26, y=.151) for x0, q in ((-W / 2 + .04, 'l'), (-W / 6 + .02, 'r'), (W / 6 + .02, 'r'))]

def scales(m, rng):
    """A shop balance, with one of its weights left in the pan."""
    wood, j0 = OAK, len(m.P); m.box((.36, .038, .17), wood, WOOD, .009, pos=(0, .030, 0), fine=True, solid=False); m.box((.33, .010, .14), WOODC, WOOD, .003, pos=(0, .006, 0), solid=False); m.box((.33, .006, .14), WOODL, WOOD, .003, pos=(0, .0505, 0), solid=False, fine=True)
    f = .0535; turned(m, [(.046, f), (.046, f + .006), (.040, f + .010), (.022, f + .015), (.013, f + .026), (.0105, .110), (.0150, .118), (.0150, .124), (.0100, .132), (.0085, .250), (.0130, .258), (.0130, .264), (.0090, .270), (.0090, .280), (0, .281)], BRASS, 24, METAL, False)
    a = math.radians(5); y0 = .302; T = .0032          # a fork at the top, and the beam's steel edge lying in it
    for s in (-1, 1): m.box((.014, .034, .0040), BRASS, METAL, .0015, pos=(0, .290, s * .0105), solid=False, fine=True)
    for s in (-1, 1):
        with m.at((0, y0 + .002, s * .0120), pitch=90 * s): m.lathe([(.0085, 0), (.0085, .004), (0, .005)], BRASS, METAL, 14, solid=False)
    with m.at((0, y0, 0), roll=-math.degrees(a)):
        up = lambda x: .012 * (np.abs(x) / .17) ** 2.2; hw = lambda x: .0045 + .0085 * np.clip(1 - np.abs(x) / .17, 0, 1) ** .8; x = np.linspace(-.172, .172, 25)
        E = np.concatenate([np.stack([x, up(x) + hw(x)], 1), np.stack([x, up(x) - hw(x)], 1)[::-1]]); n = len(E)
        for s in (-1, 1): q = np.stack([x, up(x)], 1); top, bot = np.c_[E[:25], np.full(25, s * T)], np.c_[E[25:][::-1], np.full(25, s * T)]; P = np.concatenate([np.stack([bot[:-1], bot[1:], top[1:]], 1), np.stack([bot[:-1], top[1:], top[:-1]], 1)]); m.tris(P, np.tile((0., 0., s), (48, 3, 1)), BRASS, METAL, solid=False)
        nx = np.roll(E, -1, 0); d_ = norm(nx - E); N = np.stack([-d_[:, 1], d_[:, 0], 0 * d_[:, 0]], 1); N *= np.sign((N[:, :2] * (E - np.c_[E[:, 0], up(E[:, 0])])).sum(1, keepdims=True) + 1e-9); A, B = np.c_[E, np.full(n, -T)], np.c_[nx, np.full(n, -T)]; Z = (0, 0, 2 * T); m.tris(np.concatenate([np.stack([A, B, B + Z], 1), np.stack([A, B + Z, A + Z], 1)]), np.repeat(np.concatenate([N, N])[:, None], 3, 1), BRASS, METAL, solid=False)
        for s in (-1, 1): m.tube([(s * .168, up(.168) + .009, 0), (s * .168, up(.168) + .0145, 0)], [.0038, .0012], BRASS, METAL, 8, solid=False)
        m.tube([(0, -.008, .013), (0, -.070, .0142), (0, -.128, .0150)], [.0024, .0017, .0007], '#2c2a28', METAL, 6, solid=False); m.box((.010, .008, .032), IRONL, METAL, .002, pos=(0, -.004, 0), solid=False, fine=True)          # the pointer hangs from the beam and leans with it
    t = np.radians(np.linspace(-32, 32, 17)); R = np.stack([np.sin(t), -np.cos(t)], 1)          # what it reads against: a quadrant, held off the column on an arm
    m.grid(lambda u, v: (lambda i, r_: np.stack([r_ * R[i, 0], y0 + r_ * R[i, 1], 0 * v + .0118], -1))(np.round(u * 16).astype(int), .108 + v * .020), 16, 1, '#e7dcc0', METAL, True, solid=False)
    for r_ in (.1075, .1285): m.tube(np.c_[r_ * R[:, 0], y0 + r_ * R[:, 1], np.full(17, .0118)], .0013, BRASS, METAL, 5, solid=False)
    for k in range(-3, 4): e = math.radians(k * 9); L = .012 if k % 3 == 0 else .007; stroke(m, [(.111 * Sn(e), y0 - .111 * C(e)), ((.111 + L) * Sn(e), y0 - (.111 + L) * C(e))], .0013, .0131, '#2c2a28')
    m.box((.008, .010, .006), BRASS, METAL, .001, pos=(0, y0 - .109, .0095), solid=False, fine=True)
    for x in (-.15, .15):
        for z in (-.062, .062): m.lathe([(.011, 0), (.014, .003), (.012, .010)], BRASS, METAL, 12, solid=False); m.P[-1] = m.P[-1] + m.stack[-1][0] @ np.array([x, .0005, z])
    W = (.017, .0145, .012, .010, .008); wt_ = lambda w: turned(m, [(w * .94, 0), (w, w * .12), (w, w * 1.45), (w * .82, w * 1.72), (w * .30, w * 1.85), (w * .28, w * 2.1), (w * .50, w * 2.3), (w * .46, w * 2.62), (0, w * 2.8)], BRASS, 16, METAL, False)
    m.box((.196, .012, .046), WOODL, WOOD, .003, pos=(-.050, f + .004, .057), solid=False, fine=True)          # their block, a hole for each
    for i, w in enumerate(W):
        with m.at((-.126 + i * .040 - i * i * .0012, f + .0103, .057)): m.lathe([(w + .0025, 0), (0, 0)], '#33241a', PLAIN, 16, solid=False, flip=False); m.N[-1] = np.abs(m.N[-1]); (wt_(w) if i else None)
    for s in (-1, 1):
        q = np.array([s * .168 * C(a), y0 - s * .168 * Sn(a) + .012 + .0125, 0]); h = np.linspace(-.4, math.pi * 1.35, 12); m.tube([q + (0, -.0065 + .0065 * C(e), .0065 * Sn(e)) for e in h], .0014, BRASS, METAL, 6, solid=False); q = q + (0, -.0145, 0)
        m.tube(loop(.0050, 11, 'xy', tuple(q + (0, -.004, 0))), .0012, BRASS, METAL, 5, solid=False); q = q + (0, -.009, 0); H = .150
        for t_ in (90, 210, 330): e = np.array([C(math.radians(t_)), 0, Sn(math.radians(t_))]); m.tube(curve([q, q + e * .036 + (0, -H * .52, 0), q + e * .0705 + (0, -H, 0)], 4), .0011, '#b99a4c', LAID, 5, solid=False); m.ball(.0024, BRASS, METAL, tuple(q + e * .0705 + (0, -H, 0)), seg=8, rings=5, solid=False)
        with m.at(tuple(q + (0, -H - .0215, 0))):
            m.lathe([(0, 0), (.026, .0010), (.050, .0060), (.066, .0145), (.0720, .0210)], BRASS, METAL, 32, solid=False); m.lathe([(.0715, .0205), (.0650, .0155), (.0495, .0072), (.026, .0022), (0, .0012)], BRASS, METAL, 32, solid=False, flip=False); m.tube(loop(.0725, 41, 'xz', (0, .0215, 0)), .0019, BRASS, METAL, 6, solid=False)
            if s > 0:
                with m.at((.010, .0014, -.006)): wt_(W[0])

# ---- the smith and the foundry ----
def skin(m, V, c, kind=METAL, crease=40, tone=None):
    """A surface through rings of points, V[ring][point], each ring anticlockwise as seen from where the rings go next. Turns sharper than `crease` degrees stay sharp. tone: how much of that colour each quad has."""
    V = np.asarray(V, float); G = np.pad(np.cross(V[1:, 1:] - V[:-1, :-1], V[1:, :-1] - V[:-1, 1:]), ((1, 1), (1, 1), (0, 0))); lim = C(math.radians(crease))
    if np.ptp(V[:, [0, -1]], axis=1).max() < 1e-6: G[:, 0], G[:, -1] = G[:, -2], G[:, 1]          # the ring closes
    U = norm(G); I = slice(1, -1); at = lambda A, i, j: A[1 + i:A.shape[0] - 1 + i, 1 + j:A.shape[1] - 1 + j]
    def n(i, j): return norm(sum(at(G, a, b) * ((at(U, a, b) * U[I, I]).sum(-1, keepdims=True) > lim) for a, b in ((0, 0), (i, 0), (0, j), (i, j))) + 1e-15)
    p = V[:-1, :-1], V[:-1, 1:], V[1:, 1:], V[1:, :-1]; q = n(-1, -1), n(-1, 1), n(1, 1), n(1, -1); T = lambda s: np.concatenate([np.stack([s[a].reshape(-1, 3) for a in o], 1) for o in ((0, 1, 2), (0, 2, 3))])
    P, N = T(p), T(q); k = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) > 1e-10
    c = c(P[k]) if callable(c) else np.asarray(rgb(c) if isinstance(c, str) else c)
    if tone is not None: c = c * np.repeat(np.tile(np.broadcast_to(tone, p[0].shape).reshape(-1, 3), (2, 1))[k][:, None], 3, 1)
    m.tris(P[k], N[k], c, kind, solid=False)
def rrect(w, h, r, z=0., n=3): a = np.radians(np.concatenate([np.linspace(q, q + 90, n + 1) for q in (0, 90, 180, 270)] + [[0]])); i = np.r_[np.repeat(range(4), n + 1), 0]; return np.stack([np.array([1, -1, -1, 1])[i] * (w / 2 - r) + r * np.cos(a), np.array([1, 1, -1, -1])[i] * (h / 2 - r) + r * np.sin(a), a * 0 + z], 1)
def cast(m, w, h, r, prof, c, q=.0006, fill=True, n=3, crease=40):
    """What a sand mould gives you: a plate w by h with round corners, its face up +z. prof: (in from the edge, how high[, corner radius]), from the outside to the middle. q: no corner is tighter."""
    V = [rrect(w - 2 * p[0], h - 2 * p[0], p[2] if len(p) > 2 else max(r - p[0], q), p[1], n) for p in prof]; skin(m, V + [V[-1] * (0, 0, 1)] * fill, c, crease=crease)

def stove(m, rng, back=.6, wall=.02):
    """A kitchen range, blackleaded once. Under water its feet went first."""
    W, D, H = .92, .58, .84; blk = '#34383b'; j0 = len(m.P); wt = wet(m); F = D / 2; o = dict(solid=False); iron = lambda c: lambda P: np.asarray(rgb(c)) * (.86 + .30 * noise(P * 19))[..., None]
    m.box((W, H, D), blk, METAL, pos=(0, H / 2, 0)); drop(m)
    for sx in (-1, 1):
        for sz in (-1, 1):                                    # cabriole legs, cast hollow in life: a knee, an ankle, a pad to stand on, and an ear along each side of the body
            with m.at((sx * (W / 2 - .034), 0, sz * (F - .034)), yaw=math.degrees(math.atan2(sx, sz))), m.at(pitch=-90):
                a = np.linspace(0, TAU, 13); skin(m, [np.stack([r * np.cos(a) * (1 + .06 * np.cos(4 * a)), -d + r * np.sin(a) * (1 + .06 * np.cos(4 * a)), a * 0 + y], 1) for y, d, r in ((0, .020, .001), (0, .020, .0175), (.003, .020, .0210), (.010, .020, .0215), (.015, .019, .0175), (.019, .0165, .0128), (.030, .010, .0104), (.050, .004, .0114), (.075, .004, .0152), (.100, .010, .0208), (.123, .0155, .0268), (.143, .0155, .0305), (.158, .010, .0325))], iron(blk), crease=60)
            for ax in (0, 1):
                e = np.linspace(0, 1, 7); L = []
                for t in e: s, y = .036 + .092 * t, .1585 - .062 * (1 - t) ** 2.1; L.append([(s, y, z) for y, z in ((y, .003), (y + .002, 0), (.160, 0), (.160, -.010), (y, -.010), (y, .003))])
                L = np.array(L); L = np.stack([sx * (W / 2 - L[..., 0]), L[..., 1], sz * (F - .008 + L[..., 2])], -1) if ax else np.stack([sx * (W / 2 - .008 + L[..., 2]), L[..., 1], sz * (F - L[..., 0])], -1); skin(m, L if (sx * sz > 0) == bool(ax) else L[:, ::-1], iron(blk))
    with m.at(pitch=-90):
        cast(m, W + .044, D + .044, .012, [(.06, .152), (.008, .152), (.002, .1545), (0, .158), (0, .169), (.0040, .1715), (.0055, .177), (.0100, .1815), (.0150, .1830), (.0165, .189), (.0195, .1935), (.0230, .195)], iron(blk), fill=False)          # skirt
        cast(m, W + .080, D + .080, .022, [(.0415, .747), (.0365, .749), (.0335, .754), (.0360, .759), (.0390, .7605), (.0390, .767), (.0370, .777), (.0315, .787), (.0230, .794), (.0150, .797), (.0150, .813)], iron(blk), fill=False)          # and cornice
        cast(m, W + .080, D + .080, .022, [(.05, .811), (.004, .811), (.001, .8135), (0, .817), (0, .833), (.0010, .8368), (.0035, .8392), (.0075, H)], '#2c2f32')
    m.quad((-W / 2, .1525, -F), (W / 2, .1525, -F), (W / 2, .1525, F), (-W / 2, .1525, F), blk, METAL, (0, -1, 0), **o)
    for s in (-1, 1):
        with m.at((s * W / 2, .465, 0), yaw=90 * s): cast(m, D, .63, .0006, [(0, -.008), (.0008, -.0042), (.0033, -.0012), (.0080, 0), (.058, 0, .014), (.0592, .0030, .0135), (.0628, .0046, .012), (.0664, .0030, .011), (.0680, -.0010, .010), (.0700, -.0065, .010), (.0750, -.0080, .008), (.108, -.0080, .020), (.1095, -.0050, .019), (.1125, -.0036, .017), (.1155, -.0050, .015), (.1170, -.0080, .014), (.1210, -.0080, .010)], iron(blk))
    holes = [(x - w / 2 - .008, y - h / 2 - .008, x + w / 2 + .008, y + h / 2 + .008) for x, y, w, h in ((-.255, .60, .32, .24), (-.255, .33, .32, .20), (.17, .47, .44, .48))]; b = W / 2 - .008
    xs = sorted({-b, b, *[q for k in holes for q in (k[0], k[2])]}); ys = sorted({.15, .78, *[q for k in holes for q in (k[1], k[3])]})
    for x0, x1 in zip(xs, xs[1:]):
        for y0, y1 in zip(ys, ys[1:]):
            if not any(k[0] < (x0 + x1) / 2 < k[2] and k[1] < (y0 + y1) / 2 < k[3] for k in holes): m.quad((x0, y0, F), (x1, y0, F), (x1, y1, F), (x0, y1, F), blk, METAL, (0, 0, 1), **o)
    m.quad((b, .15, -F), (-b, .15, -F), (-b, .78, -F), (b, .78, -F), blk, METAL, (0, 0, -1), **o)
    def door(x, y, w, h, look):
        with m.at((x, y, F)):
            m.quad((-w / 2 - .004, -h / 2 - .004, -.013), (w / 2 + .004, -h / 2 - .004, -.013), (w / 2 + .004, h / 2 + .004, -.013), (-w / 2 - .004, h / 2 + .004, -.013), '#101214', PLAIN, (0, 0, 1), **o)
            cast(m, w + .028, h + .028, .016, [(0, 0), (.0014, .0030), (.0042, .0048), (.0072, .0042), (.0092, .0018), (.0104, -.0020), (.0104, -.0130)], iron(blk), fill=False, crease=50)          # the lip it shuts against
            cast(m, w, h, .012, [(0, -.0130), (0, .0004), (.0012, .0030), (.0042, .0045), (.0340, .0045), (.0350, .0070), (.0378, .0084), (.0406, .0070), (.0418, .0032), (.0490, .0028), (.0530, .0060), (.0600, .0086), (.0640, .0086)], iron('#3d4245'), q=.007, fill=look != 'fire', crease=50)
            if look == 'fire':                                 # air for the fire comes through slots, and a second plate with slots of its own slides over them
                cut = [rrect(w - .128, h - .128, .007, .0086), rrect(.146, .034, .001, .0086), rrect(.146, .034, .001, -.004)]; skin(m, cut, iron('#3d4245'))
                for i in range(5): m.box((.013, .034, .004), '#33373a', METAL, 0, pos=((i - 2) * .026, 0, .0062), **o)
                for i in range(7): m.box((.013, .024, .0030), IRONL, METAL, 0, pos=((i - 3) * .026 + .0075, 0, .0116), **o)
                for s in (-1, 1): m.box((.169, .0075, .0030), IRONL, METAL, 0, pos=(.0075, s * .0152, .0116), **o); m.box((.186, .0060, .0072), blk, METAL, .002, pos=(0, s * .0215, .0116), fine=True, **o)
                with m.at((.0855, 0, .0130), pitch=90): turned(m, [(.0050, 0), (.0034, .0030), (.0034, .0060), (.0066, .0095), (.0062, .0130), (0, .0148)], BRASS, 9, METAL, **o)
            if look == 'ash':                                  # a drawer, with a cup to put your fingers under
                f = lambda k: lambda u, v: np.stack([.040 * k * np.cos(u * math.pi), .0245 * k * np.sin(u * math.pi) * np.cos(v * math.pi / 2), .0215 * k * np.sin(u * math.pi) * np.sin(v * math.pi / 2)], -1)
                with m.at((0, -.004, .0086)):
                    m.grid(f(1), 12, 4, BRASS, METAL, **o); point_out(m, (0, 0, 0)); m.grid(f(.95), 12, 4, BRASS, METAL, **o); point_out(m, (0, 0, 0)); m.N[-1] = -m.N[-1]; t = np.linspace(0, math.pi, 11); m.tube(np.stack([.039 * np.cos(t), t * 0, .021 * np.sin(t)], 1), .0015, BRASS, METAL, 5, **o)
                    for s in (-1, 1): m.box((.018, .013, .0030), BRASS, METAL, .0012, pos=(s * .0455, .0030, .0015), fine=True, **o); nail(m, (s * .0485, .0030, .0030), 2, 1, .0034, '#6d5230')
                return
            hx = w / 2 - .017
            for s in (-1, 1):
                with m.at((hx, s * .031, .0045), pitch=90): turned(m, [(.0088, 0), (.0088, .0018), (.0050, .0045), (.0040, .0080), (.0040, .0200), (.0052, .0230), (.0052, .0270)], BRASS, 9, METAL, **o)
            t = [(-.049, .001), (-.0465, .0050), (-.0420, .0054), (-.0375, .0030), (-.031, .0056), (-.025, .0040), (-.013, .0061), (0, .0068), (.013, .0061), (.025, .0040), (.031, .0056), (.0375, .0030), (.0420, .0054), (.0465, .0050), (.049, .001)]; m.tube([(hx, y_, .0305) for y_, _ in t], [r for _, r in t], BRASS, METAL, 10, **o)
            strap(m, [(hx - .008, 0, .0062), (hx + .010, 0, .0062), (hx + .018, 0, .0082), (hx + .038, 0, .0082)], [.017, .013, .011, .011], (0, 1, 0), IRONL, .0030, METAL, 3); nail(m, (hx - .001, 0, .0075), 2, 1, .0042, BRASS)          # the latch, and the keeper it drops behind
            strap(m, [(hx + .034, -.013, .0003), (hx + .034, -.0115, .0085), (hx + .034, -.007, .0120), (hx + .034, .007, .0120), (hx + .034, .0115, .0085), (hx + .034, .013, .0003)], .007, (1, 0, 0), IRONL, .0026, METAL, 2)
            x0 = -w / 2 - .0105; L = min(w * .42, .150)
            for s in (-1, 1):
                y_ = s * (h / 2 - .0185)
                m.tube([(x0, y_ + k * .0122 + e, .0128) for k in (-1, 0, 1) for e in (-.0057, -.0051, .0051, .0057)], [.0050, .0063, .0063, .0050] * 3, IRONL, METAL, 8, **o); m.tube([(x0, y_ + e, .0128) for e in (-.0218, -.0200, .0200, .0218)], [.0018, .0042, .0042, .0018], BRASS, METAL, 7, **o)          # three knuckles on a pin
                strap(m, [(x0 - .0185, y_, .0020), (x0 - .010, y_, .0024), (x0 - .004, y_, .0072)], .036, (0, 1, 0), IRONL, .0026, METAL, 2); [nail(m, (x0 - .0125, y_ + e * .0110, .0034), 2, 1, .0030, IRONB) for e in (-1, 1)]
                strap(m, [(x0 - .001, y_, .0185), (x0 + .006, y_, .0158), (x0 + .013, y_, .0088), (x0 + .021, y_, .0064), (x0 + L * .72, y_, .0064), (x0 + L * .80, y_, .0064), (x0 + L * .90, y_, .0064), (x0 + L, y_, .0064)], [.0112, .0125, .0170, .0190, .0130, .0080, .0150, .0015], (0, 1, 0), IRONL, .0032, METAL, 2)
                for e in (.24, .52, .885): nail(m, (x0 + L * e, y_, .0078), 2, 1, .0040, IRONB)
    door(-.255, .60, .32, .24, 'fire'); door(-.255, .33, .32, .20, 'ash'); door(.17, .47, .44, .48, 'oven')
    rnd = np.linspace(0, TAU, 37); disc = lambda r, y, x=0., z=0., e=1.: (lambda a: np.stack([x + r * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** e, z + (r if e == 1 else .0042) * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** e, a * 0 + y], 1))(rnd)
    for x, z, r in ((-.24, .10, .105), (.06, .12, .085), (-.24, -.14, .075), (.05, -.13, .085)):         # hob rings: a rim, a ring, and a lid with a slot for the lifter
        with m.at((x, H, z)), m.at(yaw=x * 97 + z * 311), m.at(pitch=-90):
            q = r * .60; k = 6 if z > 0 else 12; V = [disc(r + .012, 0), disc(r + .0106, .0034), disc(r + .008, .0045), disc(r + .0010, .0045), disc(r - .0010, .0008), disc(r - .0030, .0045), disc(q + .0010, .0045), disc(q - .0010, .0008), disc(q - .0030, .0045), disc(.0125, .0045, 0, -q * .42, .5), disc(.0120, .0009, 0, -q * .42, .5), disc(.0001, .0009, 0, -q * .42)]
            skin(m, V[:k] + [V[-1] + (0, q * .42, 0)] * (k < 9), IRONL, tone=np.array([.8, .9, 1, .06, .06, .94, .06, .06, 1.06, .06, .06][:k - (k > 9)])[:, None, None]); k < 9 or m.box((.0030, .0090, .0022), IRONB, METAL, 0, pos=(.001, -q * .42, .0030), **o)
    yr, zr = .74, F + .065; t = [(-.0245, .002), (-.0235, .0085), (-.0175, .0125), (-.0110, .0100), (-.0070, .0062), (-.0045, .0118), (-.0010, .0118), (.0010, .0100)]; m.tube([(-W / 2 - .02 + e, yr, zr) for e, _ in t] + [(W / 2 + .02 - e, yr, zr) for e, _ in t[::-1]], [r for _, r in t] + [r for _, r in t[::-1]], BRASS, METAL, 12, **o)            # towel rail
    for s in (-1, 1):
        x = s * .4445; m.tube([(x + e, yr, zr) for e in (-.0085, -.0070, .0070, .0085)], [.0110, .0142, .0142, .0110], BRASS, METAL, 14, **o)
        with m.at((x, yr, F), pitch=90): turned(m, [(.0088, 0), (.0088, .003), (.0058, .006), (.0050, .012), (.0062, .030), (.0062, .036), (.0085, .044), (.0085, .056)], BRASS, 10, METAL, **o)
    g = np.random.default_rng(8); lb, lf = [.170, .157, .1545, .124, .114, .070, .030, 0], [0, .030, .075, .12, .165, .212, .226, .236, .2445, .2725, .275, .300]; arc = np.linspace(0, math.pi, 6)[1:-1]; R = .0125          # the towel is one piece: up behind the rail, over, and down in front
    side = np.r_[-np.ones(len(lb)), arc * 0, np.ones(len(lf))]; d = np.r_[lb, arc * 0, lf]; pz = np.r_[-R * np.ones(len(lb)), -R * np.cos(arc), R * np.ones(len(lf))]; py = np.r_[0 * np.array(lb), R * np.sin(arc), 0 * np.array(lf)] - d; hem = np.r_[lb[:2], np.zeros(len(side) - 4), lf[-2:]] > 0; th = np.where(hem, .0024, .0011); nz, ny = pz / R * (d == 0) + side * (d > 0), np.where(d == 0, py / R, 0); V = []
    for u in (0, .10, .17, .22, .27, .33, .41, .50, .59, .66, .71, .77, .86, 1):
        fold = .023 * math.exp(-((u - .27) / .12) ** 2) + .018 * math.exp(-((u - .71) / .13) ** 2) - .004; k = 1 - np.exp(-(d / .11) ** 1.4); x = .18 + (u - .5) * .215 * (1 - .13 * k) + .006 * k * math.sin(u * 9) + .010 * d * side; z = zr + pz + side * k * fold * np.where(side > 0, 1, .55) + .010 * k * (side > 0); y = yr + py - (.006 * math.sin(u * 5 + 1) ) * (d > .15) * np.where(side > 0, 1, .5) + (g.uniform(-.004, .012) if wt else 0) * hem
        V.append(np.concatenate([np.stack([x, y + ny * th * i, z + nz * th * i], 1)[::i] for i in (1, -1)])); V[-1] = np.vstack([V[-1], V[-1][:1]])
    V = np.array(V); n_ = len(d); flat = lambda q: np.vstack([(q[:n_] + q[2 * n_ - 1:n_ - 1:-1]) / 2, ((q[:n_] + q[2 * n_ - 1:n_ - 1:-1]) / 2)[::-1], (q[:1] + q[2 * n_ - 1:2 * n_]) / 2]); V = np.concatenate([[flat(V[0])], V, [flat(V[-1])]])
    e = (d[1:] + d[:-1]) / 2; band = ((e > .114) & (e < .124)) & (side[1:] < 0) | ((e > .212) & (e < .226) | (e > .236) & (e < .2445)) & (side[1:] > 0); q = np.r_[band, False, band[::-1], False][:, None]; cl = np.where(q, rgb('#4f6f86'), rgb('#cdbf98')); cl = cl * .50 + np.asarray(rgb(MUD)) * .20 if wt else cl
    skin(m, V, np.ones(3), CLOTH, 70, cl)
    fx, fz = .30, -.16                                      # flue: collar, lengths of pipe, damper
    with m.at((fx, H, fz)):
        turned(m, [(.115, 0), (.112, .012), (.090, .018), (.084, .05), (.078, .055)], blk, 16, METAL, False)
        for y0, y1 in ((.04, .70), (.68, 1.16)): m.lathe([(.070, y0), (.070, y1 - .03), (.074, y1 - .025), (.074, y1)], tint(IRONB, rng, .9, 1.1), METAL, 14)
        out = -(back + fz) - .12; a = np.radians(np.linspace(0, 90, 7)); el = [(0, 1.14 + .15 * math.sin(q), -.15 + .15 * math.cos(q)) for q in a]        # it turns and goes out through the wall
        m.tube([(0, 1.10, 0)] + el + [(0, 1.29, out)], .071, tint(IRONB, rng, .9, 1.1), METAL, 14, solid=False)
        turned_wall = wall - .02 - (back + fz); m.tube([(0, 1.29, turned_wall - .01), (0, 1.29, turned_wall + .030), (0, 1.29, turned_wall + .034)], [.125, .125, .118], IRONL, METAL, 22, solid=False); m.tube([(0, 1.29, turned_wall), (0, 1.29, turned_wall + .060)], .080, IRONL, METAL, 16, solid=False)       # an iron plate where it meets the plaster
        for q in (1, 3, 5): m.tube([np.array(el[q]) * .97 + np.array(el[q - 1]) * .03, el[q]], .0745, IRONL, METAL, 14, solid=False)
        m.tube([(-.085, .42, 0), (.10, .42, 0)], .008, IRONL, METAL, 6, solid=False); rod(m, [(.10, .42, 0), (.125, .42, .0), (.13, .44, 0), (.13, .47, 0)], .007, BRASS, n=3)
    if wt:
        g = own(rng); rusty(m, j0, -.42, 13, .34); silt(m, -W / 2 - .01, -D / 2, W / 2 + .02, D / 2 + .01, g, .016, 'b', 12, .40, y=H + .0002); stood(m, j0, .085, .45)
        for x, y, L, w, z in ((-.434, .490, .105, .013, 0), (-.434, .665, .110, .012, 0), (-.079, .575, .130, .015, 0), (.399, .455, .150, .015, 0), (-.112, .556, .058, .014, .0045), (.373, .427, .110, .016, .0045), (-.2065, .322, .038, .010, .0086), (-.3035, .322, .036, .009, .0086)):
            rust(m, x, y, F + z + .0017, L, w, g, '#34383b', '#8a5026')
    with m.at((-.24, H + .005, .10), yaw=-35): (pot if wt else kettle)(m, rng)
    with m.at((.095, H + .005, .13)):
        m.lathe([(0, 0), (.080, 0), (.092, .012), (.095, .10), (.101, .104), (.095, .108), (.088, .10), (.086, .014), (0, .012)], '#7f3b33', METAL, 18, solid=False); m.lathe([(.099, .106), (.06, .122), (.012, .130), (.010, .142), (.017, .15), (.012, .158), (0, .16)], '#7f3b33', METAL, 18, solid=False)
        for s in (-1, 1): rod(m, [(s * .093, .075, -.025), (s * .118, .078, -.018), (s * .118, .078, .018), (s * .093, .075, .025)], .006, INK, n=4)

def kettle(m, rng, c='#3f6f8f'):
    """Enamel on tin: dark at every rim, a spout you could pour from, and ears that hold the handle."""
    c = np.asarray(rgb(c)); rim = c * .32; o = dict(solid=False); B = curve([(.0885, .0010, 0), (.0970, .0060, 0), (.1010, .0200, 0), (.1005, .0360, 0), (.0960, .0600, 0), (.0860, .0830, 0), (.0700, .1040, 0), (.0540, .1170, 0), (.0500, .1190, 0)], 3)[:, :2]; at_ = lambda y: np.interp(y, B[:, 1], B[:, 0])
    m.lathe([(0, .0030), (.080, .0030), (.0845, 0), (.0885, .0010)], c * .6, METAL, 24, **o); m.lathe(B, c, METAL, 36, crease=80, **o)
    m.lathe([(.0995, .0050), (.1022, .0080), (.1030, .0125), (.1024, .0165), (.1008, .0190)], rim, METAL, 36, crease=80, **o); m.lathe([(.0490, .1165), (.0525, .1172), (.0542, .1195), (.0542, .1225), (.0525, .1245), (.0490, .1252)], rim, METAL, 30, crease=80, **o)
    m.lathe(curve([(.0495, .1245, 0), (.0460, .1310, 0), (.0340, .1375, 0), (.0160, .1410, 0), (.0070, .1425, 0)], 2)[:, :2], c, METAL, 30, crease=80, **o); m.lathe(np.concatenate([[(.0095, .1415), (.0088, .1435), (.0062, .1448)], curve([(.0058, .1475, 0), (.0085, .1510, 0), (.0128, .1555, 0), (.0136, .1605, 0), (.0100, .1650, 0), (0, .1670, 0)], 3)[:, :2]]), rim, METAL, 18, crease=60, **o)
    # the spout: rolled, let into the side, its lip turned back, and open
    P = curve([(.074, .036, 0), (.110, .050, 0), (.133, .081, 0), (.150, .112, 0), (.1745, .1300, 0)], 5)[:, :2]; d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1)[:, None]; r = np.interp(np.linspace(0, 1, len(P)), [0, .12, .35, .7, .92, 1], [.031, .0275, .0205, .0138, .0118, .0128]); a = np.linspace(0, TAU, 17)
    def wall(P, d, r, flip=False): V = np.stack([np.stack([P[:, 0] - d[:, 1] * r * C(q), P[:, 1] + d[:, 0] * r * C(q), r * Sn(q) * .94], 1) for q in (a if not flip else a[::-1])], 1); return V
    def faced(V, c_, s=1): skin(m, V, c_, METAL, 80); e = m.P[-1].mean(1); q = np.array([m.point(p) for p in V[:, :-1].mean(1)]); near = q[np.argmin(((e[:, None] - q[None]) ** 2).sum(-1), 1)]; f = (m.N[-1].mean(1) * (e - near)).sum(1); m.N[-1] = m.N[-1] * (np.sign(np.median(f)) * s)
    faced(wall(P, d, r), c); e, t = P[-1], d[-1]; k = np.array([(0, .0128), (.0012, .0140), (.0028, .0142), (.0038, .0132), (.0036, .0118), (.0020, .0110)]); faced(wall(e + t * k[:, :1], np.repeat(t[None], 6, 0), k[:, 1]), rim)
    k = np.array([(.0024, .0111), (-.008, .0104), (-.020, .0104)]); faced(wall(e + t * k[:, :1], np.repeat(t[None], 3, 0), k[:, 1]), rim * .55, -1); q = e - t * .0195; V = wall(q[None], t[None], np.array([.0110]))[0]; m.tris([[(*q, 0), V[i], V[i + 1]] for i in range(16)], np.tile((*t, 0.), (16, 3, 1)), '#07080a', PLAIN, **o)
    # the ears, riveted on, and the handle sprung through them
    for s in (-1, 1):
        strap(m, [(s * (at_(.088) + .0010), .088, 0), (s * (at_(.098) + .0012), .098, 0), (s * .0745, .1070, 0), (s * .0750, .1180, 0), (s * .0750, .1300, 0)], [.020, .022, .019, .016, .010], (0, 0, s), rim, .0024, METAL, 3)
        with m.at((s * (at_(.0935) + .0020), .0935, 0), roll=-s * 52): m.ball(.0034, IRONB, METAL, (0, 0, 0), .55, 9, 4, **o)
        rod(m, [(s * .0705, .1230, 0), (s * .0790, .1232, 0), (s * .0850, .1275, 0), (s * .0890, .1400, 0), (s * .0895, .1640, 0), (s * .0760, .1980, 0), (s * .0520, .2185, 0), (s * .0360, .2245, 0)], .0040, IRONB, seg=8, n=4); m.ball(.0054, IRONB, METAL, (s * .0700, .1230, 0), 1, 9, 5, **o)
    G = curve([(-.0440, .0046, 0), (-.0420, .0074, 0), (-.0340, .0092, 0), (-.0180, .0106, 0), (0, .0100, 0), (.0180, .0106, 0), (.0340, .0092, 0), (.0420, .0074, 0), (.0440, .0046, 0)], 2)[:, :2]; m.tube([(x, .2245 + .0022 * (1 - (x / .044) ** 2), 0) for x, _ in G], list(G[:, 1]), WOODC, WOOD, 16, **o)
    for s in (-1, 1): m.tube([(s * .0436, .2245, 0), (s * .0462, .2243, 0)], .0066, IRONB, METAL, 12, **o)
    g = np.random.default_rng(6)
    for a_, y, q in ((.75, .031, .0058), (2.6, .028, .0046), (-2.2, .029, .0062)): j = len(m.P); blot(m, 0, y, q * 1.45, .0006, '#c4bba6', g, 13, 0, .22); blot(m, q * .06, y, q, .0022, '#4c4340', g, 11, 0, .26); onto(m, at_, a_, j=j)          # knocked off: ground coat, then iron
def pot(m, rng, c='#8e5233'):
    """The other kettle: copper, squat and wide, with a swan's neck, gone green where the solder is."""
    o = dict(solid=False); j = len(m.P); tn = '#6f7a78'
    B = curve([(.108, 0, 0), (.116, .004, 0), (.121, .016, 0), (.120, .034, 0), (.111, .056, 0), (.090, .074, 0), (.064, .084, 0), (.060, .087, 0)], 4)[:, :2]; side = lambda y: np.interp(y, B[:, 1], B[:, 0]); m.lathe([(0, 0), (.108, 0)], c, METAL, 40, **o); m.lathe(B, c, METAL, 48, crease=80, **o); m.lathe([(.1195, .0200), (.1222, .0215), (.1222, .0245), (.1195, .0262)], c, METAL, 36, **o); m.lathe([(.0585, .085), (.0635, .0880), (.0635, .0925), (.0585, .0945)], BRASS, METAL, 30, **o); m.lathe(curve([(.0590, .0935, 0), (.054, .100, 0), (.036, .106, 0), (.014, .109, 0)], 3)[:, :2], c, METAL, 36, crease=80, **o); m.lathe(curve([(.014, .109, 0), (.0085, .1115, 0), (.0065, .116, 0), (.0115, .1215, 0), (.0135, .1275, 0), (.0095, .1335, 0), (0, .1355, 0)], 4)[:, :2], c, METAL, 24, crease=80, **o)
    P = curve([(.100, .030, 0), (.140, .036, 0), (.158, .062, 0), (.160, .092, 0), (.176, .116, 0), (.198, .118, 0)], 6); m.tube(P, list(np.interp(np.linspace(0, 1, len(P)), [0, .25, .7, 1], [.026, .0185, .0100, .0085])), c, METAL, 24, **o); e = P[-1]; m.tube([e, e + (.0045, .0002, 0)], [.0100, .0098], BRASS, METAL, 20, **o); q = np.linspace(0, TAU, 29); y_ = float(np.interp(.119, P[:8, 0], P[:8, 1])) + .0255 * np.cos(q); z_ = .0255 * np.sin(q); m.tube(np.stack([np.sqrt(side(y_) ** 2 - z_ ** 2) + .0002, y_, z_], 1), .0030, c, METAL, 8, **o)          # flanged, and sweated on
    m.tube([e + (.0048, 0, 0), e + (.0010, 0, 0)], [.0075, .0070], '#15120f', METAL, 12, **o)
    for s in (-1, 1):                                     # feet for the handle, lying on the slope, two rivets in each
        with m.at((s * .078, float(np.interp(.078, B[::-1, 0], B[::-1, 1])) + .0010, 0), roll=-s * 21.5): m.box((.019, .0030, .036), BRASS, METAL, .001, fine=True, **o); [nail(m, (s * .001, .0014, z), 1, 1, .0033, BRASS) for z in (-.0125, .0125)]
    q = curve([(-.078, .0795, 0), (-.088, .140, 0), (-.066, .184, 0), (0, .197, 0), (.066, .184, 0), (.088, .140, 0), (.078, .0795, 0)], 6); strap(m, [q[i] for i in range(0, len(q), 3)], .017, (0, 0, 1), BRASS, .0042, METAL, 3); m.tube([(-.046, .1935, 0), (-.042, .1975, 0), (0, .2015, 0), (.042, .1975, 0), (.046, .1935, 0)], [.006, .0105, .0115, .0105, .006], WALNUT, WOOD, 12, **o)
    for i in range(j, len(m.P)): b = local(m, i); q = np.clip((fbm(b * 34 + 5, 2) - .50) * 5 + .9 * (b[..., 1] < .03) + .6 * np.exp(-((b[..., 1] - .088) / .008) ** 2) - .35, 0, .75)[..., None] * (np.asarray(m.K[i]) == METAL)[:, None, None]; m.C[i] = m.C[i] * (1 - q) + rgb('#4f7a68') * q * (.7 + .6 * noise(b * 80))[..., None]


def bench(m, rng, W=1.6):
    """Cast-iron ends, wooden slats."""
    c = '#2f4a44'; j0 = len(m.P); r = own(rng); wt = wet(m)
    for s in (-1, 1):
        with m.at((s * (W / 2 - .13), 0, 0)):
            F = lambda pts, r, w=.036: strap(m, [(0, y, z) for z, y in pts], w, (1, 0, 0), c, r * 1.7, METAL, 3)
            F([(.24, .012), (.215, .02), (.20, .12), (.215, .28), (.19, .40), (.12, .435)], .014); F([(-.27, .012), (-.245, .02), (-.20, .16), (-.185, .32), (-.20, .42), (-.235, .60), (-.285, .84), (-.315, .88), (-.335, .855), (-.32, .835)], .014)
            F([(.19, .40), (.05, .415), (-.10, .400), (-.195, .40)], .013); F([(.20, .13), (.08, .19), (-.06, .19), (-.20, .15)], .010, .026)
            F([(.21, .40), (.255, .50), (.235, .615), (.14, .655), (-.03, .645), (-.235, .615)], .013); strap(m, [(0, .600, .245), (0, .652, .16), (0, .668, .02), (0, .655, -.12)], [.030, .054, .054, .030], (1, 0, 0), c, .014, METAL, 4)
            for z, y0, z1, y1 in ((.10, .3685, .10, .408), (.10, .2285, .10, .184), (-.055, .3685, -.055, .402), (-.055, .2285, -.055, .192), (.172, .30, .210, .302), (-.127, .30, -.187, .302), (.0155, .30, .029, .30)): strap(m, [(0, y0, z), (0, y1, z1)], .018, (1, 0, 0), c, .015, METAL)          # one casting: every ring runs into its neighbours
            for z, y, r_ in ((.10, .30, .070), (-.055, .30, .070), (.0, .530, .1035)):
                strap(m, loop(r_, 12, 'yz', (0, y, z)), .022, (1, 0, 0), c, .012, METAL); q = [(0, y + r_ * .80 * C(k * TAU / 5) , z + r_ * .80 * Sn(k * TAU / 5)) for k in range(5)]
                for k in range(5): e = np.array(q[k]); o = np.array([0, y, z]); strap(m, [o + (e - o) * .18, o + (e - o) * .62, e + (e - o) * .16], [.010, .018, .008], (1, 0, 0), c, .010, METAL, 1)          # a flower in each ring, as cast
                with m.at((0, y, z), roll=-90 * s): m.lathe([(.020, -.012), (.022, 0), (.020, .012), (.010, .017), (0, .017)], c, METAL, 10, solid=False)
            for sz in (.24, -.27): m.box((.060, .014, .080), c, METAL, .005, pos=(0, .007, sz), fine=True, solid=False); nail(m, (s * .016, .014, sz), 1, 1, .008, IRONL)
    low = int(r.integers(3)) if wt else -1; n_ = [(q, 0) for q in (-1 + .26 / W, 1 - .26 / W)]
    for i, (z, y, p) in enumerate(((.165, .443, 9), (.085, .438, 2), (.0, .432, 2), (-.085, .430, 0), (-.165, .436, -8))): plank(m, (W, .026, .072), OAK, (0, y, z), rng, .008, .15, pitch=p, nails=n_, solid=False, face=1)
    for i, (y, z) in enumerate(((.565, -.205), (.67, -.232), (.775, -.258))):
        if i == low:                                          # one end has let go
            with m.at((-W / 2 + .13, y, z), roll=-r.uniform(3.5, 6)): plank(m, (W - .02, .082, .024), OAK, (W / 2 - .13, 0, 0), rng, .007, .15, pitch=-13, nails=n_[:1], solid=False, face=2)
        else: plank(m, (W, .082, .024), OAK, (0, y, z), rng, .007, .15, pitch=-13, nails=n_, solid=False, face=2)
    if wt: rusty(m, j0, -.30, 21, .16); stood(m, j0, r.uniform(.09, .13)); [silt(m, x0, -.19, x1, .195, r, .017, q, 9, .30, y=.446) for x0, x1, q in ((-W / 2 + .02, -W / 2 + .42, 'lb'), (W / 2 - .34, W / 2 - .02, 'rb'))]
    m.box((W, .05, .42), WOODL, WOOD, pos=(0, .43, 0)); drop(m, .035); m.box((W, .34, .06), WOODL, WOOD, pos=(0, .67, -.235)); drop(m)


def sawn(m, E, th, color, kind=WOOD, b=.005, solid=False):
    """A board cut to outline E (anticlockwise, seen from +z), th thick about z = 0, its edges rubbed round."""
    E = np.asarray(E, float); r = lambda q: np.roll(q, -1, 0); d = norm(np.column_stack([r(E) - E, np.zeros(len(E))]))[:, :2]; o = np.column_stack([d[:, 1], -d[:, 0]]); a = np.roll(o, 1, 0); v = a + o; v /= np.maximum((v * o).sum(1, keepdims=True), .35)
    I = E - v * b; soft = (a * o).sum(1) > .8; mean = norm(a + o); n0, n1 = np.where(soft[:, None], mean, o), np.where(r(soft)[:, None], r(mean), o); on = lambda q, z: np.column_stack([q, np.full(len(q), z)]); flat = lambda q: on(q, 0)          # corners stay corners, curves run smooth
    k = {tuple(p): i for i, p in enumerate(map(tuple, I))}; F = np.array([[k[tuple(p)] for p in t] for t in ears(map(tuple, I))]); h = th / 2; P, N = [], []
    for s in (-1, 1): Z = np.array((0., 0., s)); P.append(on(I, s * h)[F if s > 0 else F[:, ::-1]]); N.append(np.broadcast_to(Z, P[-1].shape))
    def strip(A, za, B, zb, na, nb, ma, mb):
        p, q, u, w = on(A, za), on(B, zb), on(r(B), zb), on(r(A), za); P.extend([np.stack([p, q, u], 1), np.stack([p, u, w], 1)]); N.extend([np.stack([na, nb, mb], 1), np.stack([na, mb, ma], 1)])
    f0, f1 = flat(n0), flat(n1); strip(E, h - b, E, b - h, f0, f0, f1, f1)
    for s in (-1, 1): Z = np.tile((0., 0., s), (len(E), 1)); strip(I, s * h, E, s * (h - b), Z, f0, Z, f1)
    m.tris(np.concatenate(P), np.concatenate(N), color, kind, solid=solid)


def pew(m, rng, W=1.6):
    """A church pew: shaped ends, a panelled back, a ledge for books behind."""
    def bow(*p): return [tuple(q) for q in np.array(curve([(z, y, 0) for z, y in p], 6))[:, :2]]
    E = [(-.27, .0), (.24, .0), (.24, .055), *bow((.24, .055), (.222, .075), (.215, .105), (.213, .24), (.215, .40), (.232, .46), (.243, .52), (.232, .58), (.195, .615), (.12, .632), (.04, .643), (-.06, .655), (-.115, .69), (-.145, .76), (-.155, .85), (-.165, .925), (-.188, .97), (-.228, .99), (-.27, .978), (-.293, .94), (-.292, .86), (-.278, .72), (-.27, .60))[1:]]
    for s in (-1, 1):
        with m.at((s * (W / 2 - .022), 0, 0), yaw=-90): sawn(m, E, .042, tint(WOODC, rng), WOOD, .006)          # its front, +z of the pew, is to the right of the drawing
        with m.at((s * (W / 2 - .022), .24, -.02), yaw=90 * s): panel(m, .30, .26, WOODC, (0, 0, .018), rng, frame=.035, th=.012)
    for i in range(3): plank(m, (W - .05, .026, .135), WOODL, (0, .44, -.13 + i * .137), rng, .007, .05, solid=False)
    n = 6; j = len(m.P)
    for i in range(n): plank(m, ((W - .06) / n + .0014, .44, .016), WOODL, (-(W - .06) / 2 + (i + .5) * (W - .06) / n, .68, -.215), rng, .006, .05, solid=False, pitch=-6)
    m.refine(j, lambda k: .17)          # or the light on each board has a corner to corner crease
    m.box((W - .03, .05, .055), WOODC, WOOD, .012, pos=(0, .915, -.24), fine=True, solid=False); m.box((W - .05, .06, .03), WOODC, WOOD, .006, pos=(0, .47, -.20), fine=True, solid=False)
    m.box((W - .26, .02, .13), WOODC, WOOD, .005, pos=(0, .72, -.295), fine=True, solid=False); m.box((W - .26, .035, .014), WOODC, WOOD, .004, pos=(0, .735, -.355), fine=True, solid=False)          # it stops short of the ends, on two brackets
    for s in (-1, 1): m.tris([[(s * (W / 2 - .24) + q, y, z) for y, z in p] for q, f in ((-.011, 1), (.011, -1)) for p in ([((.71, -.235), (.60, -.235), (.71, -.345))[::f]])], [[(-f, 0, 0)] * 3 for f in (1, -1)], WOODC, WOOD, solid=False); x = s * (W / 2 - .24); m.quad((x - .011, .60, -.235), (x + .011, .60, -.235), (x + .011, .71, -.345), (x - .011, .71, -.345), WOODC, WOOD, (0, -.707, -.707), solid=False)
    m.box((W, .05, .44), WOODL, WOOD, pos=(0, .43, 0)); drop(m, .025); m.box((W, .52, .06), WOODL, WOOD, pos=(0, .66, -.225)); drop(m)


def lamp_post(m, x, y, z, seed=0, lit=False):
    g = '#33453f'; rng = np.random.default_rng(seed)
    with m.at((x, y, z), yaw=seed * 45 + 20, roll=(seed * 37 % 7 - 3) * .5):
        m.lathe([(.25, 0), (.25, .10), (.235, .12), (.14, .124)], STN2, STONE, 8, solid=True)
        m.lathe([(.19, .12), (.19, .16), (.165, .19), (.150, .21), (.150, .62), (.160, .635), (.160, .66), (.120, .70), (.085, .76), (.095, .785), (.095, .81), (.072, .835)], g, METAL, 8, crease=30)
        for i in range(8):                                    # a panel on each face of the foot
            with m.at((0, .41, 0), yaw=i * 45 + 22.5): m.box((.072, .30, .012), '#3f554e', METAL, .005, pos=(0, 0, .1405), fine=True, solid=False)
        def flute(u, v):
            a = u * TAU; r = np.interp(v, [0, 1], [.066, .046]) * (1 + .085 * np.cos(a * 8)); return np.stack([r * np.cos(a), .83 + v * 1.95, r * np.sin(a)], -1)
        m.grid(flute, 32, 6, g, METAL); face_out(m)
        m.lathe([(.046, 2.74), (.066, 2.76), (.066, 2.785), (.05, 2.80), (.05, 2.86), (.078, 2.90), (.085, 2.925), (.055, 2.95), (.036, 2.98), (.036, 3.05), (.085, 3.085), (.10, 3.10), (.10, 3.115), (0, 3.115)], g, METAL, 14, solid=False)
        m.tube([(-.30, 2.83, 0), (.30, 2.83, 0)], .013, g, METAL, 7, solid=False)                      # the bar a ladder leans on
        for s in (-1, 1):
            m.ball(.024, g, METAL, (s * .31, 2.83, 0), seg=9, rings=6, solid=False)
            rod(m, [(s * .044, 2.60, 0), (s * .10, 2.70, 0), (s * .20, 2.72, 0), (s * .22, 2.826, 0)], .008, g, n=4); rod(m, [(s * .05, 2.94, 0), (s * .10, 3.00, 0), (s * .09, 3.09, 0)], .007, g, n=4)
        n = 6; r0, r1, y0, y1 = .095, .175, 3.13, 3.50; at = lambda r, i, yy: np.array([r * C(i * TAU / n), yy, r * Sn(i * TAU / n)])
        broken = int(seed) % 6 if seed % 3 == 0 else -1
        for i in range(n):
            a, b, c, d = at(r0, i, y0), at(r0, i + 1, y0), at(r1, i + 1, y1), at(r1, i, y1)
            for p, q, r in ((a, d, .009), (a, b, .008), (d, c, .009)): m.tube([p, q], r, g, METAL, 5, solid=False)
            if i != broken: m.quad(*(q * (.97, 1, .97) for q in (b, a, d, c)), '#f0cf8e' if lit else '#7d8f8d', GLASS, solid=False)
        m.lathe([(.030, 3.12), (.022, 3.16), (.012, 3.18), (.012, 3.25), (.024, 3.255), (.024, 3.27), (.018, 3.28), (.022, 3.34), (.010, 3.38), (0, 3.385)], CREAM, PLAIN, 9, solid=False)      # burner and mantle
        m.lathe([(.205, 3.485), (.212, 3.50), (.205, 3.515), (.150, 3.575), (.105, 3.655), (.098, 3.67), (.098, 3.70), (.112, 3.705), (.112, 3.72), (.060, 3.755), (.022, 3.775), (.018, 3.80), (.030, 3.825), (.020, 3.85), (.007, 3.875), (.004, 3.94), (0, 3.945)], g, METAL, 12, solid=False); m.lathe([(.20, 3.49), (0, 3.50)], INK, METAL, 6, solid=False, flip=True)
        for i in range(n): m.ball(.013, g, METAL, tuple(at(.205, i, 3.52)), seg=6, rings=4, solid=False)


def plank_door(m, x, y, w, h, color, ang, rng, solid=True, arch=None, z=-.33, up=1):
    """Ledged and braced, hinged on the left of the opening, opening inwards. Outside faces +z. arch: springing, half width and rise of the opening's round head, which the boards are cut to. up=-1: it will be stood on its head, so the lock and the braces are put on the other way up."""
    with m.at((x + .02 * bool(arch), y, z), yaw=ang):          # hung at the inner face, or it couldn't swing clear of its own arch
        n = 6; bw = w / n
        for i in range(n):
            b = h - .03 - .012 * rng.random(); c = tint(color, rng, .9, 1.06); a0, a1 = i * bw + .0025, (i + 1) * bw - .0025
            if not arch: m.box((bw - .005, b, .034), c, PAINT, .007, pos=((i + .5) * bw, b / 2 + .015, 0), solid=False, fine=True); continue
            X = np.linspace(a0, a1, 5); Yt = np.minimum(b, arch[0] - .025 + arch[2] * np.sqrt(np.clip(1 - ((X + .02 - arch[1]) / arch[1]) ** 2, 0, 1)))
            for s in (1, -1):
                for u, v, p, q in zip(X, X[1:], Yt, Yt[1:]): m.quad((u, .015, s * .017), (v, .015, s * .017), (v, q, s * .017), (u, p, s * .017), c, PAINT, (0, 0, s), solid=False)
            for u, v, p, q in zip(X, X[1:], Yt, Yt[1:]): m.quad((u, p, .017), (v, q, .017), (v, q, -.017), (u, p, -.017), c * .8, WOOD, (0, 1, 0), solid=False)
            for u, p, s in ((X[0], Yt[0], -1), (X[-1], Yt[-1], 1)): m.quad((u, .015, -.017), (u, .015, .017), (u, p, .017), (u, p, -.017), c * .6, PAINT, (s, 0, 0), solid=False)
        m.box((w, h - .03, .05), color, PAINT, pos=(w / 2, h / 2, 0), solid=solid); drop(m)
        top = h - .32 if not arch else arch[0] - .16
        for q in (.30, h * .5, top): m.box((w - .08, .12, .026), tint(color, rng, .84, .98), PAINT, .006, pos=(w / 2, q, -.030), solid=False, fine=True)
        for a, b in ((.30, h * .5), (h * .5, top)):
            dy = b - a - .10; L = math.hypot(w - .2, dy)
            with m.at((w / 2, (a + b) / 2, -.030), roll=up * math.degrees(math.atan2(dy, w - .2))): m.box((L - .06, .10, .024), tint(color, rng, .84, .98), PAINT, .006, solid=False, fine=True)
        for q in (.30, top):                                  # it opens inwards, so the hinges are inside, across the ledges
            with m.at((-.004, q, -.043), yaw=180): hinge(m, w * .78, .048, rng, -1, (-.05, -.012), rgb(color))
        for q in (.30, h * .5, top):                          # and outside, the heads of the nails that hold those on
            for i in range(n):
                for e in (-.030, .030): nail(m, ((i + .5) * bw + rng.normal(0, .004) + e, q + e * .8, .017), 2, 1, .0085)
        for s in (1, -1):                                   # lock plate and ring, both sides
            z = s * .018; ly = lambda q: 1.02 + q if up > 0 else h - 1.005 - q; m.box((.075, .15, .005), IRONB, METAL, 0, pos=(w - .10, ly(0), z), solid=False)
            m.tube(loop(.036, 17, 'xy', (w - .10, ly(-.005), z + s * .014)), .0055, IRONL, METAL, 6, solid=False); m.ball(.011, IRONL, METAL, (w - .10, ly(.033), z + s * .009), seg=8, rings=5, solid=False); m.box((.007, .018, .002), '#0d0e10', PLAIN, 0, pos=(w - .10, ly(-.055), z + s * .003), solid=False)


def log(m, a, b, r0, r1, rng, color='#8a7a68', bend=.03, solid=False, seg=14, row=.17, knots=1.6, cap=True):
    """A round timber from a to b as it grew: tapered, crooked, a little out of round, swollen where the branches were lopped. Returns the middle of its top."""
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = np.linalg.norm(d); t = d / L; x = norm(np.cross(t, (.31, .2, 1) if abs(t[1]) > .5 else (0, 1, 0))); y = np.cross(t, x)
    n = max(3, round(L / row)); ph = rng.uniform(0, 6, 5); K = [(rng.uniform(.06, .92), rng.uniform(0, 1), rng.uniform(.10, .26)) for _ in range(rng.poisson(L * knots * .6))]; c = tint(color, rng)
    mid = lambda u: a + d * u[..., None] + (x * (bend * np.sin(u * 3.1 + ph[0]))[..., None] + y * (bend * np.sin(u * 2.5 + ph[1]))[..., None] - x * bend * math.sin(ph[0]) - y * bend * math.sin(ph[1])) * (u ** .7)[..., None]
    def f(u, v):
        q = v * TAU; r = (r0 + (r1 - r0) * u) * (1 + .035 * np.sin(2 * q + ph[2] + u * 2) + .025 * np.sin(3 * q + ph[3] - u * 5) + .03 * np.sin(u * L * 4 + ph[4]))
        for ku, kv, kr in K: r = r + r1 * kr * np.exp(-((u - ku) * L / .075) ** 2 - (((v - kv + .5) % 1 - .5) * TAU / .42) ** 2)
        return mid(u) + (x * np.cos(q)[..., None] + y * np.sin(q)[..., None]) * r[..., None]
    m.grid(f, n, seg, c, DEAD, solid=solid); face_out(m)
    if cap:                                                  # sawn off, and weathered round at the rim
        e = f(np.full(seg + 1, 1.), np.linspace(0, 1, seg + 1)); o = mid(np.array(1.)); h = o + t * r1 * .24; e2 = o + (e - o) * .76 + t * r1 * .16
        T = [[e[i], e[i + 1], e2[i + 1]] for i in range(seg)] + [[e[i], e2[i + 1], e2[i]] for i in range(seg)] + [[e2[i], e2[i + 1], h] for i in range(seg)]
        k = lambda p_: norm(norm(p_ - o) + t * .8); Q = np.array(T); m.tris(Q, np.array([[k(p_) for p_ in tr] for tr in T]), c * .72, DEAD, 0, False, ((Q - o) @ x, (Q - o) @ y))
        if r1 > .05:                                         # rings, and a crack from the heart
            up = lambda q_, s_: o + (e[q_ % seg] - o) * s_ + t * (r1 * (.24 - .08 * min(s_ / .76, 1)) + .0012) ; R = []
            for s_ in np.arange(.12, .76, .105):
                for i in range(seg): a_, b_, c_, d_ = up(i, s_), up(i + 1, s_), up(i + 1, s_ + .022), up(i, s_ + .022); R += [[a_, b_, c_], [a_, c_, d_]]
            m.tris(np.array(R), np.tile(t, (len(R), 3, 1)), c * .50, DEAD, 0, False); g_ = int(rng.integers(seg)); u_, w_ = up(g_, .74), up(g_, .0); s2 = norm(np.cross(t, u_ - w_)) * r1 * .035; m.tris(np.array([[w_, u_ - s2, u_ + s2]]) + t * .0008, np.tile(t, (1, 3, 1)), c * .22, DEAD, 0, False)
    return mid(np.array(1.))

def plumb(m, i, y0, y1):
    """Lean the crooked pole that is piece i and what follows until its heart is over x = z = 0 at y0 and y1. Returns where its heart is at a height."""
    q = local(m, i).reshape(-1, 3); f = [np.polyfit(q[:, 1], q[:, k], 6) for k in (0, 2)]; g = lambda y: np.stack([np.polyval(p, y) for p in f], -1); a, b = g(y0), g(y1); d = lambda y: a + (b - a) * ((np.asarray(y, float) - y0) / (y1 - y0))[..., None]
    for k in range(i, len(m.P)): R, t = m.stack[-1]; e = local(m, k); s = d(e[..., 1]); m.P[k] = (e - np.stack([s[..., 0], 0 * s[..., 0], s[..., 1]], -1)) * (R[:, 0] @ R[:, 0]) @ (R / (R[:, 0] @ R[:, 0])).T + t
    return lambda y: (lambda v: (float(v[0]), 0, float(v[1])))(g(np.array(float(y))) - d(np.array(float(y))))

def signpost(m, r, y, no, rng, a=0.0, c='#2f5a78', at=lambda y: (0, 0, 0)):
    """What a pole in a town gets: a cap of tin nailed down, an enamel number, iron steps, old staples. r(y): its radius; y: its top."""
    with m.at(at(y - .01)): m.lathe([(r(y) + .010, y - .030), (r(y) + .011, y + .006), (r(y) * .8, y + .034), (0, y + .052)], IRONL, METAL, 16, solid=False); [m.ball(.004, IRONB, METAL, ((r(y) + .010) * C(q), y - .012, (r(y) + .010) * Sn(q)), .6, 6, 4, solid=False) for q in np.linspace(0, TAU, 7)[:-1]]
    with m.at(at(1.86)):
        j = len(m.P); Y = 1.86; m.box((.105, .078, .0022), c, METAL, 0, pos=(0, Y, .0025), solid=False); m.box((.093, .066, .0006), '#e9e2cf', METAL, 0, pos=(0, Y, .0040), solid=False); n = len(str(no)); [[stroke(m, [((x - .45) * .024 + (i - (n - 1) / 2) * .030, Y - .023 + q * .024) for x, q in t], .0052, .0046, c, 4) for t in HAND[ch][0]] for i, ch in enumerate(str(no))]
        R = lambda q: r(q) + .0006; onto(m, R, a, j=j)
        for s in (-1, 1):
            with m.at((0, Y + s * .032, 0), yaw=math.degrees(a)): nail(m, (0, 0, r(Y) + .004), 2, 1, .0045, IRONB)
    for i in range(7):                                        # the linesman's steps, out of a child's reach
        q = a + math.pi / 2 + (i % 2) * math.pi; h = 2.25 + i * .33
        if h < y - .55: d = np.array([Sn(q), 0, C(q)]); p = np.array([0, h, 0]) + at(h); rod(m, [p + d * (r(h) - .01), p + d * (r(h) + .085), p + d * (r(h) + .105) + (0, .006, 0), p + d * (r(h) + .108) + (0, .026, 0)], .0075, IRONB, seg=7, n=3)

def pole(m, h, r0, r1, rng, color='#8a7a68', bend=.03, solid=None, start=0.0):
    return log(m, (0, start, 0), (0, h, 0), r0, r1, rng, color, bend, solid)

def collar(m, y, r, h=.05, color=IRONB, seg=14):
    band(m, lambda q: r, y - h / 2, y + h / 2, color, seg, .007)

def sinker(m, rng):
    """What holds the ferry's buoy where it is: a block of stone with an iron eye let into it, and the slack of the chain, dropped in a heap."""
    m.box((.62, .40, .50), STN2, STONE, .045, pos=(0, .19, 0)); m.box((.09, .012, .09), IRONB, METAL, .002, pos=(0, .394, 0), solid=False, fine=True); m.tube(loop(.062, 15, 'xy', (0, .425, 0)), .013, IRONB, METAL, 7, solid=False)
    q = np.array([(0, .47, 0), (.015, .440, .11), (.03, .425, .215), (.045, .385, .285), (.05, .20, .305), (.09, .03, .37), (.30, .018, .47), (.50, .02, .36), (.46, .02, .16), (.62, .018, .02), (.86, .02, .10), (.90, .02, .32), (.72, .05, .42), (.52, .055, .30), (.66, .06, .14), (.88, .05, .20), (1.06, .02, .40), (1.10, .018, .62)])
    p = curve(list(map(tuple, q)), 8); d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; n = int(d[-1] / .066); at = lambda s: np.stack([np.interp(s, d, p[:, k]) for k in range(3)], -1)
    for i in range(n):                                        # each link lies across the last
        c, t = at((i + .5) * .066), norm(at((i + .5) * .066 + .01) - at((i + .5) * .066 - .01)); up = np.array([0, 1., 0]) if abs(t[1]) < .8 else np.array([0, 0, 1.]); w = norm(np.cross(t, up)); v = np.cross(w, t); a = math.pi / 4 * (1 if i % 2 else -1); w, v = w * math.cos(a) + v * math.sin(a), v
        g = np.linspace(0, 2 * math.pi, 11); m.tube(c + t * (np.cos(g) * .046)[:, None] + w * (np.sin(g) * .027)[:, None], .0085, tint(['#6b4630', '#5a4034', '#77503a'][i % 3], rng, .85, 1.1), METAL, 5, solid=False)

    with m.at((-.62, .012, .10)): ropecoil(m, .30, 9, .016, own(rng))          # and the length of rope that reaches from there to the top of the lake


def wash_pole(m, rng, h=4.75, arm=.62, no=0):
    """One end of a washing line: a pole with a braced arm and two pulleys, in a stone shoe, with somewhere to hang the peg bag."""
    m.lathe([(.30, -.05), (.30, .16), (.26, .22), (.17, .25), (0, .25)], STN2, STONE, 22)
    j = len(m.P); pole(m, h, .092, .058, rng, bend=.045, start=.1); mid = plumb(m, j, .28, h - .33); collar(m, .30, .098); collar(m, h - .33, .068, .06); g = own(rng)
    for k in range(3):                                       # wedged upright in its shoe
        with m.at((.112 * C(k * 2.1 + .4), .262, .112 * Sn(k * 2.1 + .4)), yaw=-math.degrees(k * 2.1 + .4), roll=8): m.box((.030, .085, .070), OAK, WOOD, .005, solid=False)
    signpost(m, lambda y: np.interp(y, [0, h], [.094, .062]), h + .008, (int(g.choice([2, 4, 6, 7, 8, 9])), no)[no > 0], g, g.uniform(0, 6), at=mid)
    y = h - .33
    for s in (-1, 1):
        plank(m, (arm, .062, .05), WOODC, (0, y, s * .062), rng, .008, 0, solid=False)
        with m.at((s * .15, y - .16, 0), roll=s * 47): m.box((.40, .035, .035), WOODC, WOOD, .006, fine=True, solid=False)
        with m.at((s * (arm / 2 - .06), y - .06, 0)):
            m.tube([(0, .11, 0), (0, .03, 0)], .006, IRONB, METAL, 5, solid=False); m.tube(loop(.014, 9, 'yz', (0, .02, 0)), .004, IRONB, METAL, 5, solid=False)
            with m.at((0, -.035, 0), roll=90): m.lathe([(0, -.012), (.045, -.012), (.045, -.007), (.034, -.002), (.034, .002), (.045, .007), (.045, .012), (0, .012)], IRONL, METAL, 14, solid=False)
            for q in (-1, 1): m.box((.004, .10, .018), IRONB, METAL, 0, pos=(q * .017, -.012, 0), solid=False)
            nail(m, (0, .06, .09), 2, 1, .008, IRONB); nail(m, (0, .06, -.09), 2, -1, .008, IRONB)
    m.tube([(0, y, -.09), (0, y, .09)], .010, IRONB, METAL, 7, solid=False)
    with m.at(mid(h - .12)):                                 # a block near the top: the arm rides on two rings, and the halyard lets it down to be hung with washing
        nail(m, (.060, h - .10, 0), 0, 1, .010, IRONB); m.tube([(.055, h - .10, 0), (.120, h - .10, 0), (.125, h - .125, 0)], .006, IRONB, METAL, 6, solid=False); m.box((.030, .085, .034), OAK, WOOD, .008, pos=(.125, h - .165, 0), solid=False, fine=True)
    collar(m, y - .30, .074, .05); a, b = np.asarray(mid(h - .17)), np.asarray(mid(1.21))
    m.tube([a + (.145, h - .175, 0), a * .5 + b * .5 + (.135, (h + 1.2) / 2, .008), b + (.100, 1.36, .02)], .005, ROPE, LAID, 5, solid=False); m.tube([a + (.106, h - .175, 0), (.100, y + .03, 0)], .005, ROPE, LAID, 5, solid=False); m.tube(loop(.012, 9, 'xy', (.100, y + .022, 0)), .004, IRONB, METAL, 5, solid=False)
    with m.at(mid(1.21)): rod(m, [(.055, 1.30, .02), (.11, 1.33, .02), (.13, 1.38, .02)], .008, IRONB, n=3); rod(m, [(.055, 1.12, .02), (.11, 1.09, .02), (.13, 1.04, .02)], .008, IRONB, n=3)          # cleat, with the slack wound on
    with m.at(mid(1.21)):
        for i in range(5): m.tube(loop(1, 13, 'yz', (0, 0, 0)) * (0, .15 + .004 * i, .012 + .003 * i) + (.095 + .004 * (i % 2), 1.21, .02), .005, ROPE, LAID, 5, solid=False)

def dolly(m, x, y, s=1.0):
    """A split peg, pushed down over the line."""
    with m.at((x, y, 0), scale=s):
        m.lathe([(0, .0365), (.006, .0355), (.0085, .030), (.0070, .024), (.0055, .021), (.0080, .016), (.0085, .008)], PINE, WOOD, 8, solid=False)
        for q in (-1, 1): m.box((.0135, .066, .0062), PINE, WOOD, 0, pos=(0, -.024, q * .0062), solid=False)

def garment(m, kind, c, rng, w=.62):
    """Pegged at the origin along x, hanging down with its own weight. Shirts, trousers and socks have a front and a back, with air between."""
    a = rng.uniform(0, 6); c = rgb(c); pale = c * .55 + rgb(CHALK) * .45; dark = c * .62; g = np.random.default_rng(int(a * 1e6)); o = dict(solid=False)
    W = lambda x, d: .035 * np.sin(x * 11 + a) * np.minimum(d * 3, 1) + .02 * np.sin(x * 23 + d * 3 + a) * np.minimum(d * 2, 1)
    def tube(Y, X, H, T, nu=18, nv=12, ink=None, sag=0., open_=None, calm=0.):    # at depths Y: middle X, half width H, half thickness T
        def f(u, v):
            q = v * (len(Y) - 1); at = lambda A: np.interp(q, np.arange(len(Y)), A); t = u * TAU; cs = np.cos(t); hw, d = at(H), at(Y); x = at(X) + hw * np.sign(cs) * np.abs(cs) ** .75
            fold = (np.sin(x * 60 + a * 3 + d * 6) * .30 + np.sin(x * 31 - d * 9 + a) * .30) * (1 - calm * np.exp(-((x - at(X)) / .035) ** 2)) + (1 - calm) * .20 * np.sin(d * 44 + x * 26 * np.sign(x - at(X) + 1e-9) + a) * np.exp(-((v - .5) / .22) ** 2)
            return np.stack([x, -d - sag * np.clip(1 - (cs / .92) ** 2, 0, 1) * np.exp(-d / .16) * (1.25 - .25 * np.sin(t)), W(x, d) + at(T) * np.sin(t) * (1 + fold)], -1)
        sw = lambda u, v: np.interp(v * (len(Y) - 1), np.arange(len(Y)), Y) * .55 + .002
        m.grid(f, nu, nv, ink or (lambda V: c * (.88 + .18 * fbm(V * (26, 5, 26) + a, 2))[..., None]), CLOTH, False, sway=sw, **o)
        if open_ is not None: m.grid(lambda u, v: (lambda e, k: k + (e - k) * (.92 - .92 * v)[..., None] + (0, (1 if open_ else -1) * min(.10, H[0] * .7), 0) * v[..., None])(f(u, u * 0 + open_), f(np.linspace(0, 1, 9)[:-1], np.full(8, float(open_))).mean(0)), nu, 2, c * .30, CLOTH, True, sway=lambda u, v: u * 0 + (Y[-1] if open_ else 0) * .55 + .002, **o)          # you can see up it
        return f, sw
    def on(f, sw, u0, u1, v0, v1, out, col, nu=4, nv=4): m.grid(lambda u, v: f(u0 + (u1 - u0) * u, v0 + (v1 - v0) * v) + (0, 0, out), nu, nv, col, CLOTH, True, sway=lambda u, v: sw(u, v0 + (v1 - v0) * v), **o)          # something sewn on the front
    if kind == 'sheet':
        look = g.choice(['bands', 'check', 'mended']); H = rng.uniform(.85, 1.15); b = .10 if look != 'check' else .16; n = 3 if w > .7 else 2; px = np.linspace(-w / 2 + .03, w / 2 - .03, n + 1)
        e = [0, .004]; e = sorted({0., .015, .05, .10, *(np.arange(1, 13) / 12 * (H - .22)), H - .22, H - .205, H - .185, H - .165, H - .15, H - .09, H - .025, H}); S = np.r_[-b, -b * .5, -.012, np.array(e)]
        nx = 24 if w > .7 else 18; U = np.linspace(0, 1, nx + 1)
        def f(u, v):
            s = S[np.round(v * (len(S) - 1)).astype(int)]; d = np.abs(s); x = (u - .5) * w; q = np.clip((x - px[0]) / (px[-1] - px[0]), 0, 1) * n; hang = np.sin(np.pi * (q % 1)) ** 2 * (np.abs(x) < px[-1]); sg = (.032 + .012 * np.sin(np.floor(q) * 9 + a)) * hang * np.where(s >= 0, 1, .5); k = np.clip(d / .25, 0, 1)
            z = np.where(s < 0, -.010 - d * .10, .008) + np.where(s < 0, .5, 1) * ((.034 * np.sin(np.pi * q * 2 + a) + .014 * np.sin(np.pi * q * 4 + 2 * a + d * 2)) * k + .022 * hang * np.exp(-d / .20) + .012 * np.sin(x * 48 + a) * np.exp(-d * 4) * k)
            return np.stack([x * (1 - .05 * k + .012 * np.sin(d * 5 + a)), -d - sg * np.exp(-d / .5) - .012 * np.sin(np.pi * q * 2 + a + 1) * k, z], -1)
        band = lambda s: ((s > H - .2049) & (s < H - .1851)) | ((s > H - .1651) & (s < H - .1501)) | ((s > H - .15) & (s < H - .0899)); mid = (S[:-1] + S[1:]) / 2; I = np.stack(np.meshgrid(range(nx), range(len(S) - 1), indexing='ij'), -1)
        col = np.ones((nx + 1, len(S), 3)) * c
        if look == 'bands': col[:, :-1] = np.where(band(mid)[None, :, None], mix(c, '#a8433a' if c[0] > c[2] * 1.05 else '#3a5f73', .72), col[:, :-1])
        elif look == 'check': red = rgb(g.choice(['#a8433a', '#3a5f83', '#5f7f4c'])); p, q = (np.arange(nx + 1) // 2) % 2, (np.round((S + b) / (H + b) * 13)).astype(int) % 2; k = p[:, None] * .5 + q[None] * .5; col = np.where((k == 1)[..., None], red, np.where((k > 0)[..., None], mix(red, '#e4dcc8', .52), rgb('#e4dcc8')))
        m.grid(f, nx, len(S) - 1, lambda V: col * (.93 + .14 * fbm(V * 7 + a, 2))[..., None], CLOTH, True, sway=lambda u, v: np.abs(S[np.round(v * (len(S) - 1)).astype(int)]) * .55 + .002, flat=True, **o)
        if look == 'mended': F = lambda u, s: f(u, np.interp(s, S, np.arange(len(S)) / (len(S) - 1))); m.grid(lambda u, v: np.stack([(q := f(.58 + .20 * u, np.full(v.shape, 10 / (len(S) - 1))))[..., 0], q[..., 1] - .17 * v + .02 * u, q[..., 2] + .007], -1), 6, 3, mix(c, '#5f86a0', .55), CLOTH, True, sway=lambda u, v: .3 + v * .1, **o)
        pegs = tuple(px)
    elif kind == 'shirt':                                      # by the tails, arms hanging
        f, sw = tube([0, .03, .12, .22, .34, .46, .555, .60], [0, 0, .003, .004, .002, 0, 0, 0], [.225, .230, .218, .210, .212, .232, .226, .090], [.010, .020, .030, .034, .034, .032, .022, .014], 36, 22, sag=.050, open_=0, calm=.9)
        for s_ in (-1, 1):
            q, sq = tube([.400, .46, .54, .64, .76, .84, .95, 1.00, 1.03], [s_ * q for q in (.140, .172, .206, .232, .250 + .010 * s_, .262, .262 + .018 * s_, .264 + .018 * s_, .266 + .018 * s_)], [.030, .062, .074, .068, .058, .060, .047, .046, .046], [.004, .018, .030, .034, .028, .034, .028, .022, .020], 18, 18, lambda V: np.where((V[..., 1] < -.955)[..., None], pale, c * (.88 + .18 * fbm(V * (26, 5, 26) + a, 2))[..., None]), open_=1)
        m.grid(lambda u, v: (lambda x: np.stack([x * (1 + .10 * v), -.586 - .012 * np.cos(x / .088 * 1.5) - v * .050, W(x, u * 0 + .59) - .016 - .010 * v], -1))((u - .5) * .176), 10, 2, pale, CLOTH, True, sway=lambda u, v: u * 0 + .33, **o)          # the collar, fallen open: its back, and its two points
        for q in (-1, 1): m.grid(lambda u, v, q=q: (lambda x: np.stack([q * (.006 + u * .082 + v * (.006 + .016 * u)), -.590 - .010 * np.cos(x / .088 * 1.5) - v * (.046 + .030 * (1 - u) ** 1.5), W(x, u * 0 + .59) + .017 - .012 * u ** 3 + v * (.008 + .010 * np.sin(np.pi * u))], -1))(q * (.006 + u * .082)), 6, 3, pale, CLOTH, True, sway=lambda u, v: u * 0 + .33, **o)
        on(f, sw, .2425, .2575, .03, .93, .0045, c * .80, 2, 22)
        for d in np.linspace(.10, .54, 5):
            v = np.interp(d, [0, .03, .12, .22, .34, .46, .555, .60], np.arange(8)) / 7; p = f(np.array([[.25]]), np.array([[v]]))[0, 0] + (0, 0, .0070); q = np.linspace(0, TAU, 9); m.tris([[p + (.0065 * C(t0), .0065 * Sn(t0), 0), p + (.0065 * C(t1), .0065 * Sn(t1), 0), p + (0, 0, .0022)] for t0, t1 in zip(q, q[1:])], np.tile((0., 0., 1.), (8, 3, 1)), '#e9dfc8', CLOTH, d * .55, False)
        on(f, sw, .115, .185, .56, .74, .004, c * .90, 4, 3); on(f, sw, .115, .185, .72, .75, .0055, c * .72, 4, 1); pegs = (-.205, .205)
    elif kind == 'trousers':
        f, sw = tube([0, .02, .045, .12, .24, .31], [0] * 6, [.190, .192, .194, .206, .208, .150], [.012, .022, .026, .034, .038, .016], 30, 12, lambda V: np.where((V[..., 1] > -.045 - .045 * np.clip(1 - (V[..., 0] / .19) ** 2, 0, 1))[..., None], dark * 1.05, c * (.88 + .18 * fbm(V * (26, 5, 26) + a, 2))[..., None]), sag=.045, open_=0)
        kn = g.uniform(-.012, .012, 2); L = [.985, .985 - g.uniform(.02, .05)]
        for s_, k_, l_ in zip((-1, 1), kn, L):
            q, sq = tube([.20, .27, .40, .56, .66, .80, l_ - .045, l_ - .02, l_], [s_ * q + d_ for q, d_ in zip((.106, .108, .110, .116, .120, .120, .122, .122, .123), np.r_[0, 0, .3, 1, 1, .4, 0, 0, 0] * k_)], [.090, .098, .088, .076, .082, .070, .069, .072, .070], [.012, .036, .042, .034, .048, .038, .034, .036, .034], 20, 22, lambda V, l_=l_: np.where((V[..., 1] < -l_ + .046)[..., None], dark * 1.2, c * (.88 + .18 * fbm(V * (26, 5, 26) + a, 2))[..., None]), open_=1)
            if s_ == (1 if a > 3 else -1): on(q, sq, .16, .34, .42, .60, .0045, mix(c, '#5d6f7c' if c[0] > c[2] else '#a8793a', .60), 5, 5)          # a knee let in
        pegs = (-.17, .17)
    else:
        for s_ in (-1, 1):
            two = lambda V: np.where(((V[..., 1] > -.035) | (V[..., 1] < -.262) & (np.abs(V[..., 0] - s_ * .09) > .078) | (np.abs(V[..., 1] + .235) < .022) & (V[..., 0] < s_ * .09 - .018))[..., None], pale, c)
            tube([0, .02, .10, .19, .235, .27, .295, .315], [s_ * .09 + q for q in (0, 0, .002, .004, .012, .050, .082, .092)], [.040, .042, .040, .037, .046, .066, .050, .022], [.008, .014, .016, .015, .018, .018, .014, .004], 16, 16, two, open_=0)
        pegs = (-.09, .09)
    for x in pegs: dolly(m, x + g.normal(0, .003), .003)

def bollard(m, rng, h=1.0, down=3.0, rope=None):
    """A mooring pile: iron cap, rubbed waist, rope left on it if you're lucky."""
    first = len(m.P)
    r = .165; rope = rng.random() < .45 if rope is None else rope
    with m.at(yaw=rng.uniform(60, 120)):                     # the tail lies inland, never out over the drop
        m.lathe([(r * 1.04, -down), (r * 1.02, -.3), (r, 0), (r * .97, h * .35), (r * .86, h * .55), (r * .90, h * .72), (r * 1.0, h - .10)], tint('#5b4433', rng), WOOD, 12, crease=60)
        m.lathe([(r * 1.0, h - .15), (r * 1.10, h - .145), (r * 1.10, h - .02), (r * .95, h + .02), (r * .4, h + .055), (0, h + .06)], IRONB, METAL, 16, solid=False); collar(m, h * .30, r * .985, .045)
        for a in range(4):
            with m.at((0, h - .08, 0), yaw=a * 90 + 20): nail(m, (0, 0, r * 1.10), 2, 1, .013)
        if rope:
            a = np.linspace(0, TAU * 3.2, 60); m.tube(np.stack([(r * .90 + .016) * np.cos(a), h * .50 + a / TAU * .036, (r * .90 + .016) * np.sin(a)], 1), .017, ROPE, LAID, 7, solid=False)
            t = np.linspace(.2, TAU * 2.35, 62); q = .19 - .045 * t / TAU; heap = np.stack([r + .50 + q * -np.cos(t) * 1.15, .019 + .034 * np.clip(np.sin(t * .5 + 2.6), 0, 1) * (t > 5), q * np.sin(t) + .02], 1)      # slack thrown down in a heap
            rod(m, [((r + .010) * C(a[0]), h * .50, 0), (r + .025, h * .40, -.012), (r + .040, h * .24, -.02), (r + .062, .115, -.012), (r + .105, .080, .0), (r + .165, .080, .008), (r + .225, .062, .012), (r + .262, .030, .02)], .017, ROPE, LAID, 7); m.tube(np.concatenate([[(r + .262, .030, .02)], heap]), .017, ROPE, LAID, 7, solid=False)
    weather(m, first, .8)

def wheel(m, r, rng, spokes=12, w=.05):
    """Lies in the xz plane, hub along y."""
    for i in range(spokes // 2): felloe(m, r - .064, r - .005, w, (i * 2 - .5) * TAU / spokes + .006, (i * 2 + 1.5) * TAU / spokes - .006, tint(WOODC, rng), 8, WOOD)          # each carries two spokes
    m.lathe([(r - .020, -w / 2 + .004), (r - .005, -w / 2 - .001), (r + .002, -w / 2), (r + .002, w / 2), (r - .005, w / 2 + .001), (r - .020, w / 2 - .004)], IRONL, METAL, 48, solid=False)
    turned(m, [(0, -.10), (.035, -.10), (.045, -.09), (.052, -.05), (.070, -.035), (.070, .035), (.052, .05), (.045, .09), (.035, .10), (0, .10)], WOODD, 14, solid=False)
    for y in (-.075, .075): m.lathe([(.049, y - .010), (.053, y - .008), (.053, y + .008), (.049, y + .010)], IRONB, METAL, 14, solid=False)
    for i in range(spokes):
        with m.at((0, 0, 0), yaw=i * 360 / spokes):
            with m.at((0, 0, 0), roll=-90): m.lathe([(.017, .06), (.020, .10), (.013, .17), (.013, r - .14), (.018, r - .05)], tint(WOODC, rng), WOOD, 7, solid=False, crease=60)

def cart(m, rng):
    """A two-wheeled hand cart, resting on its legs."""
    first = len(m.P)
    y = .72
    for i in range(6): plank(m, (1.0 / 6 - .005, .026, 1.75), WOODL, (-.5 + (i + .5) / 6, y, 0), rng, .006, .15, nails=[(q, 0) for q in (-.9, 0, .9)], face=1)
    for s in (-1, 1):
        rod(m, [(s * .47, y - .05, -.92), (s * .47, y - .05, .55), (s * .45, y - .03, 1.05), (s * .36, y + .06, 1.55), (s * .33, y + .075, 1.78)], [*[.036] * 12, *[.032] * 6, *[.026] * 5, .022, .021][:25], WOODC, WOOD, 8, solid=True)
        for k, yy in enumerate((.10, .24)): plank(m, (.022, .115, 1.72), GREEN, (s * .51, y + yy, 0), rng, .006, .3, solid=k == 1)
        for z in (-.78, 0, .78): plank(m, (.032, .36, .05), WOODC, (s * .535, y + .13, z), rng, .006, .3, solid=False)
        plank(m, (.05, y - .05, .05), WOODC, (s * .42, (y - .05) / 2, .80), rng, .007, .5); m.tube([(s * .42, .25, .80), (s * .42, y - .06, .45)], .011, IRONB, METAL, 6, solid=False)
        with m.at((s * .65, .505, -.12), roll=90, yaw=0): wheel(m, .505, rng)
        with m.at((s * .775, .505, -.12), roll=90): m.lathe([(0, -.012), (.022, -.012), (.022, .012), (0, .012)], IRONB, METAL, 6, solid=False)
        m.box((.05, .17, .10), WOODC, WOOD, .008, pos=(s * .44, .59, -.12), fine=True, solid=False); strap(m, [(s * .44, .585, -.1725), (s * .44, .520, -.1725), (s * .44, .4835, -.145), (s * .44, .4830, -.12), (s * .44, .4835, -.095), (s * .44, .520, -.0675), (s * .44, .585, -.0675)], .030, (1, 0, 0), IRONB, .0045, METAL, 4); [nail(m, (s * .44, .568, -.12 + q * .055), 2, q, .008, IRONL) for q in (-1, 1)]          # held up to the block
    m.tube([(-.78, .505, -.12), (.78, .505, -.12)], .019, IRONB, METAL, 8, solid=False)
    m.tube([(-.36, y + .06, 1.55), (.36, y + .06, 1.55)], .019, WOODC, WOOD, 8, solid=False)
    for k, yy in enumerate((.10, .24)): plank(m, (1.02, .115, .022), GREEN, (0, y + yy, -.88), rng, .006, .3)
    for z in (-.6, .5): m.box((.94, .055, .06), WOODC, WOOD, .008, pos=(0, y - .035, z), fine=True, solid=False)
    weather(m, first, .55)

def basket(m, rng, r=.20, h=.17, fill=None):
    c = rgb('#8f7750') * rng.uniform(.88, 1.06); N, K = 26, 9                          # N stakes, K rounds, each going over one and under the next
    def wall_(u, v, s=1):
        a, k = u * TAU, np.minimum((v * K).astype(int), K - 1); q = v * K - k; bulge = np.sin(np.clip(q, 0, 1) * math.pi) ** .6
        R = r * (.78 + .22 * v ** .8) + (.0075 * bulge + .0045 * bulge * np.cos(a * N / 2 + k * math.pi)) * s; return np.stack([R * np.cos(a), .006 + v * h, R * np.sin(a)], -1)
    def dye(V): a = np.arctan2(V[..., 2], V[..., 0]); k = np.clip((V[..., 1] - .006) / h * K, 0, K - .01); f = np.abs(k % 1 - .5) * 2; return c * ((.92 + .12 * np.sin(np.floor(k) * 5.1)) * (1 - .42 * f ** 3) * (.90 + .14 * np.cos(a * N / 2 + np.floor(k) * math.pi)))[..., None]
    m.grid(lambda u, v: wall_(1 - u, v), N * 2, K * 3, dye, CLOTH, solid=False); m.grid(lambda u, v: wall_(u, v, -1) * (.965, 1, .965), N * 2, K * 2, lambda V: dye(V) * .8, CLOTH, solid=False)
    a = np.linspace(0, TAU, 73)
    for k in (0, math.pi): m.tube(np.stack([(r + .006 * np.cos(a * 18 + k)) * np.cos(a), h + .010 + .007 * np.sin(a * 18 + k), (r + .006 * np.cos(a * 18 + k)) * np.sin(a)], 1), .0095, tint(c, rng, .88, 1.04), CLOTH, 5, solid=False)      # the rim, two canes twisted
    for s in (-1, 1): t = np.linspace(0, math.pi, 9); m.tube(np.stack([s * (r + .006 + .012 * np.sin(t)), h + .006 + .050 * np.sin(t), .055 * np.cos(t)], 1), .0075, tint(c, rng, .8, .95), CLOTH, 6, solid=False); xh = math.sqrt((r + .009) ** 2 - .055 ** 2); [m.tube([(s * (xh - .012), h - .056, q * .053), (s * (xh - .003), h - .022, q * .055), (s * (r + .006), h + .006, q * .055)], [.0045, .0065, .0075], c * .86, CLOTH, 6, solid=False) for q in (-1, 1)]          # its ends driven down beside the stakes
    for i in range(N): a = i * TAU / N; v = np.linspace(.02, 1.02, 7); q = r * (.78 + .22 * np.minimum(v, 1) ** .8) + .0040; m.tube(np.stack([q * C(a), .006 + v * h, q * Sn(a)], 1), .0030, c * .62, CLOTH, 4, solid=False)          # what it is all woven round
    m.lathe([(r * .80, .012), (0, .012)], '#7d6238', CLOTH, 20, solid=False, flip=False)
    if fill:
        kind = {'#a8433a': 'apple', '#c98f34': 'onion', '#7d8c3e': 'cabbage'}[fill]; got = []; bed_ = .40 if kind == 'cabbage' else .55; m.lathe([(r * (.795 if kind == 'cabbage' else .840), h * bed_), (0, h * (bed_ + .07))], '#4a3a26' if kind != 'cabbage' else '#4c5a30', PLAIN, 14, solid=False, flip=False)
        for i in range(dict(apple=17, onion=16, cabbage=5)[kind]):      # each one rolls to the lowest place it finds
            sz = rng.uniform(.033, .040) * (2.05 if kind == 'cabbage' else 1); best = None
            for _ in range(24):
                a, q = rng.uniform(0, TAU), math.sqrt(rng.random()) * (r * .90 - sz); x, z = q * C(a), q * Sn(a); y = h * (bed_ + .05) + sz * .8
                for X, Yy, Z, T in got:
                    d2 = (x - X) ** 2 + (z - Z) ** 2; t = (sz + T) * .97
                    if d2 < t * t: y = max(y, Yy + math.sqrt(t * t - d2) * .9)
                if best is None or y < best[1]: best = (x, y, z, sz)
            if kind == 'cabbage':                         # four of them side by side and one in the hollow, as a greengrocer would
                a = i * TAU / 4 + .5 + .16 * (sz - .075) / .007; q = r * .872 - sz * .97; x, z = (q * C(a), q * Sn(a)) if i < 4 else (.004, -.003); best = (x, h * .46 + sz * .84 if i < 4 else max(Yy + math.sqrt(max((sz + T) ** 2 * .90 - (x - X) ** 2 - (z - Z) ** 2, 0)) * .95 for X, Yy, Z, T in got), z, sz)
            got.append(best)
            with m.at(best[:3], yaw=rng.uniform(0, 360), pitch=rng.normal(0, 38 if kind != 'cabbage' else 14), roll=rng.normal(0, 38 if kind != 'cabbage' else 14), scale=sz): produce(m, kind, rng)

def _near(W, V, k):
    """What a grid's points were given, looked up again from where its corners are."""
    from scipy.spatial import cKDTree
    return k.reshape(-1)[cKDTree(V.reshape(-1, 3)).query(np.asarray(W).reshape(-1, 3))[1]].reshape(W.shape[:-1])

def produce(m, kind, rng):
    """An apple, an onion or a cabbage, about 1 across the middle from its centre."""
    ph = rng.uniform(0, 6, 4); red = rng.uniform(.25, 1.0)
    if kind == 'cabbage':
        g = np.random.default_rng(int(ph[0] * 1e6)); wrapped = lambda a, y: ((a * .5 + ph[1] + 1.7 * y) / TAU) % 1.          # one leaf over another, its edge winding over the crown
        def head(u, v):
            t, a = v * math.pi, u * TAU; w = wrapped(a * 2, -np.cos(t)); k = .97 + .045 * w * np.sin(t) ** .5 + .022 * np.sin(a * 7 + ph[2] + 3 * np.cos(t)) * np.sin(t); return np.stack([np.sin(t) * np.cos(a) * k, -np.cos(t) * .84 * k, np.sin(t) * np.sin(a) * k], -1)
        pale = lambda V: rgb('#bcc983') * (.72 + .36 * np.clip(V[..., 1:2] * .6 + .5, 0, 1)) + .11 * (np.abs(np.sin(np.arctan2(V[..., 2], V[..., 0]) * 5 + 2.4 * V[..., 1] + ph[3])) ** 22)[..., None] - .07 * (wrapped(np.arctan2(V[..., 2], V[..., 0]) * 2, V[..., 1]) < .10)[..., None]
        m.grid(head, 22, 11, pale, PLAIN, solid=False); face_out(m); m.lathe([(.17, -1.02), (.19, -.86), (.24, -.74)], '#c9c49a', PLAIN, 10, solid=False); m.lathe([(0, -1.02), (.17, -1.02)], '#d6cfa8', PLAIN, 10, solid=False)
        for i in range(6):                                   # loose outer leaves: ribbed, rolling back at the edge
            a0, wd, cu, c = i * TAU / 6 + g.uniform(-.25, .25), g.uniform(.78, .98), g.uniform(.05, .10), tint('#7f9c4c' if i % 2 else '#6d8c45', rng, .85, 1.12); w0 = g.uniform(0, 6)
            def leaf(u, v, inner=0., a0=a0, wd=wd, cu=cu):
                x = (u - .5) * 2; end = (.66 if i % 2 else .58) - .15 * np.abs(x) ** 2.6 + .014 * np.sin(x * 6 + w0); t = math.pi * (.10 + end * v); a = a0 + x * wd * (.40 + .72 * np.clip(v * 1.7, 0, 1) - .16 * v ** 3)
                k = 1.030 + .02 * (i % 2) + cu * np.clip(v - .66, 0, 1) ** 1.8 * 5.2 * (.70 + .30 * np.sin(x * 4 + w0)) + .030 * np.sin(v * 6 + x * 5 + w0) * x ** 2 * v + .040 * np.exp(-(x / .055) ** 2) * (1 - .6 * v) - inner * .022 * np.clip((1 - np.abs(x)) * 8, 0, 1) * np.clip((1 - v) * 8, 0, 1)
                return np.stack([np.sin(t) * np.cos(a) * k, -np.cos(t) * .88 * k, np.sin(t) * np.sin(a) * k], -1)
            uv = np.stack(np.meshgrid(np.linspace(0, 1, 11), np.linspace(0, 1, 9), indexing='ij'), -1); x_, v_ = (uv[..., 0] - .5) * 2, uv[..., 1]; rib = np.exp(-(x_ / (.075 - .045 * v_)) ** 2) + .55 * np.exp(-(((v_ * 4.6 - np.abs(x_) * 1.5) % 1 - .5) / .13) ** 2) * (np.abs(x_) < .85) * (v_ > .1)
            for inner in (0., 1.):
                V = leaf(uv[..., 0], uv[..., 1], inner); m.grid(lambda u, v, V=V: V, 10, 8, lambda W, q=mix(c, '#a9ba72', .45 * inner), rb=rib, V=V: q * (.80 + .24 * np.clip(W[..., 1:2] + .5, 0, 1.2)) + .15 * _near(W, V, rb)[..., None], PLAIN, solid=False); point_out(m, (0, -.1, 0))
                if inner:                                 # light comes over its edge, and through it
                    o, up_ = m.point((0, 0, 0)), m.point((0, 1, 0)) - m.point((0, 0, 0)); q = m.P[-1] - o; s2 = up_ @ up_; y = (q @ up_) / s2; T_ = norm(up_ - q * ((q @ up_) / (q * q).sum(-1))[..., None]); m.N[-1] = norm(-m.N[-1] + T_ * (9.0 * np.clip((y + .1) / .4, 0, 1))[..., None])
        return
    if kind == 'apple':
        def skin(u, v):
            t, a = v * math.pi, u * TAU; r = np.sin(t) ** .9 * (1.02 - .12 * np.cos(t) * -1 * .9 * 0 + .07 * -np.cos(t)); y = -np.cos(t) * .88 - .46 * np.exp(-((math.pi - t) / .42) ** 2) + .20 * np.exp(-(t / .30) ** 2); k = 1 + .025 * np.cos(a * 5 + ph[0]) * (v < .5); return np.stack([r * np.cos(a) * k, y, r * np.sin(a) * k], -1)
        A, B = np.asarray(rgb('#a92f2a')), np.asarray(rgb('#c9a545'))
        def dye(V):
            a = np.arctan2(V[..., 2], V[..., 0]); w = np.clip(red + .55 * np.cos(a - ph[1]) + .16 * np.sin(a * 17 + ph[2]) + .10 * np.sin(a * 31) - .5 * np.exp(-((1 - V[..., 1]) / .35) ** 2) * (np.hypot(V[..., 0], V[..., 2]) < .5), 0, 1)[..., None]; return (B + (A - B) * w) * (.92 + .10 * V[..., 1:2])
        m.grid(skin, 14, 10, dye, PLAIN, solid=False); face_out(m)
        m.tube([(0, .36, 0), (.03, .72, .01), (.12, 1.02, .03)], .045, '#5a4326', WOOD, 4, solid=False)
    else:
        def skin(u, v):
            t, a = v * math.pi, u * TAU; r = np.where(v < .72, np.sin(np.minimum(t / .80, math.pi)) ** .8 * 1.0, 0); r = np.interp(v, [0, .06, .2, .4, .58, .74, .84, .92, 1], [0, .42, .86, 1.0, .90, .52, .20, .11, .15]); y = np.interp(v, [0, .06, .2, .4, .58, .74, .84, .92, 1], [-.84, -.80, -.55, -.05, .42, .78, .98, 1.22, 1.46]); return np.stack([r * np.cos(a) + .22 * np.maximum(0, y - .9) ** 1.5, y, r * np.sin(a)], -1)
        c = tint(['#c48a3c', '#b9743a', '#d2a45a'][int(rng.integers(3))], rng, .9, 1.08)
        m.grid(skin, 14, 11, lambda V: c * (.90 + .13 * np.sin(np.arctan2(V[..., 2], V[..., 0]) * 14 + ph[0]) - .25 * np.clip(V[..., 1] - .8, 0, 1) - .22 * np.clip(-V[..., 1] - .6, 0, 1))[..., None], PLAIN, solid=False); face_out(m)
        for i in range(5): a = i * 1.3 + ph[1]; m.tube([(.10 * C(a), -.80, .10 * Sn(a)), (.22 * C(a), -.98, .22 * Sn(a))], .014, '#a89468', CLOTH, 3, solid=False)

def stall(m, rng, color):
    """A market stall: counter on trestles, striped awning with a scalloped edge, still laid out."""
    first = len(m.P)
    W = 2.6
    for sx in (-1, 1):
        for z, h in ((-.70, 2.42), (.70, 2.02)):
            with m.at((sx * 1.22, 0, z)): m.box((.07, h, .07), WOODC, WOOD, .012, pos=(0, h / 2, 0), fine=True); m.box((.085, .10, .085), IRONB, METAL, .006, pos=(0, .05, 0), fine=True, solid=False)
        beam(m, (sx * 1.22, 2.505 - .042, -.92), (sx * 1.22, 2.505 - .2857 * 1.90 - .042, .98), .05, .06)
        plank(m, (.04, .09, 1.36), WOODC, (sx * 1.18, .78, 0), rng, .007, 0, solid=False); plank(m, (.04, .07, 1.36), WOODC, (sx * 1.18, .22, 0), rng, .007, 0, solid=False)
        beam(m, (sx * 1.22, 2.06, -.67), (sx * 1.22, 2.42 - .2857 * .36 - .03, -.34), .035, .035); beam(m, (sx * 1.22, 1.70, .67), (sx * 1.22, 2.42 - .2857 * 1.06 - .03, .36), .035, .035)
        beam(m, (sx * 1.19, 2.08, -.70), (sx * .90, 2.36, -.70), .035, .035); beam(m, (sx * 1.19, 1.68, .70), (sx * .90, 1.96, .70), .035, .035)
    for i in range(6): plank(m, (W, .026, 1.30 / 6 - .006), WOODL, (0, .845, -.65 + (i + .5) * 1.30 / 6), rng, .007, .1, solid=False)
    m.box((W, .05, 1.3), WOODL, WOOD, pos=(0, .835, 0)); drop(m, .025)
    for i in range(2): plank(m, (W - .1, .115, .022), color, (0, .755 - i * .125, .665), rng, .006, .15, solid=i == 0)
    for z, y in ((-.70, 2.38), (.70, 1.98)): m.box((W, .055, .055), WOODC, WOOD, .008, pos=(0, y, z), fine=True, solid=False)
    n = 9; w = 3.0 / n; ph = rng.uniform(0, 6); torn = int(rng.integers(1, n - 1)); eyes = np.linspace(-1.44, 1.44, 13)
    def hang(x, z):                                          # slack between the rails, heavy in the middle, pulled up tight at every lacing
        t = np.clip((z + .7) / 1.4, 0, 1); a = np.clip(1 - (x / 1.24) ** 2, 0, 1); pull = np.cos((x + 1.44) / .24 * TAU) * .5 + .5
        end = np.exp(-np.abs(z - 1.02) / .16) + np.exp(-np.abs(z + .92) / .16)
        return 2.505 - (z + .92) * .2857 - .115 * a ** .8 * np.sin(t * math.pi) ** .9 - .012 * a * np.sin(x * 9 + ph + z * 3) * np.sin(t * math.pi) - .016 * (1 - pull) * end
    for i in range(n):
        c = [color, CHALK][i % 2]; x0 = -1.5 + i * w; cut = .60 if i == torn else 1.0
        def top(u, v, x0=x0, cut=cut):
            z = -.92 + v * 1.94 * (1 if cut == 1 else cut + .05 * np.sin(u * 7) + .03 * np.sin(u * 19)); return np.stack([x0 + u * w, hang(x0 + u * w, z), z], -1)
        def dirt(V, c=c): x, z = V[..., 0], V[..., 2]; return rgb(c) * (1 - .30 * np.clip(noise(np.stack([x * 2.2 + ph, x * 0, z * 2.2], -1)) * 1.8 - .7, 0, 1) - .16 * np.clip(1 - np.abs(z) / .55, 0, 1) * np.clip(1 - (x / 1.1) ** 2, 0, 1))[..., None]
        m.grid(top, 6, 12, dirt, CLOTH, True, solid=False)
        if cut < 1:                                          # this one gave: it hangs through, in ribbons
            for k, (a, b, L) in enumerate(((.02, .30, .62), (.34, .63, .44), (.66, .97, .74))):
                def rib(u, v, a=a, b=b, L=L, k=k): q = a + (b - a) * (.5 + (u - .5) * (1 - .55 * v ** 2)); z0 = -.92 + 1.94 * (cut + .05 * math.sin((a + b) * 3.5)) - .02; x = x0 + q * w + .03 * np.sin(v * 5 + k) * v; return np.stack([x, hang(x0 + q * w, z0 + 0 * q) - .004 - v * L, z0 + .10 * v * (1 - v) + .025 * np.sin(v * 7 + k * 2 + u * 2) * v], -1)
                m.grid(rib, 3, 8, dirt, CLOTH, True, sway=lambda u, v, L=L: v * L * .5, solid=False)
        h = .13 + .008 * rng.normal(); lean = rng.normal(0, .02)
        def hem(u, v, x0=x0, h=h, lean=lean): e = h + .055 * np.sin(u * math.pi) ** .7; x = x0 + u * w; return np.stack([x + lean * v, hang(x, 1.02 + 0 * u) - v * e, 1.02 + (.014 * np.sin(v * 2 + x0 * 5) + .018 * np.sin(u * 5 + x0 * 7)) * v], -1)
        m.grid(hem, 8, 4, dirt, CLOTH, True, sway=lambda u, v: v * .12, solid=False)
    yb = 2.505 - 1.94 * .2857
    m.tube([(-1.54, yb - .018, 1.005), (1.54, yb - .018, 1.005)], .015, WOODC, WOOD, 8, solid=False)
    for x in eyes:                                           # laced to its bar
        m.tube([(x - .012, yb + .004, .965), (x - .004, yb + .012, 1.0), (x + .004, yb - .010, 1.030), (x + .010, yb - .038, 1.012), (x + .012, yb - .030, .975)], .0052, ROPE, CLOTH, 5, solid=False)
        m.ball(.010, BRASS, METAL, (x - .012, yb + .008, .958), .35, 7, 4, solid=False)
    x = -1.0
    for f in rng.permutation(['#a8433a', '#c98f34', '#7d8c3e', None]):
        with m.at((x + rng.uniform(-.05, .05), .86, rng.uniform(-.1, .28)), yaw=rng.uniform(0, 90)): basket(m, np.random.default_rng(int(abs(x) * 9999) + len(m.P)), rng.uniform(.17, .215), rng.uniform(.13, .19), None if f is None else str(f))
        x += rng.uniform(.48, .62)
    weather(m, first, .45)

def ratchet(m, pin):
    """A toothed wheel about the x axis, and the pawl that holds the load; it would have the +z side come up. Its pin runs to x = pin, where there is something to carry it."""
    a = np.arange(14) * TAU / 14 + .295 - TAU / 14; w = lambda r, a, x: np.stack([a * 0 + x, r * np.cos(a), r * np.sin(a)], -1); e = TAU / 14; h = .014
    for x, s in ((h, 1), (-h, -1)): T = np.concatenate([np.stack([w(0, a, x), w(.124, a, x), w(.100, a + e, x)], 1)]); m.tris(T, np.full(T.shape, (s, 0., 0.)), IRONL, METAL, solid=False)
    for r0, a0, r1, a1, nn in ((.124, a, .100, a + e, lambda q: w(1., q, 0) - w(0, q, 0)), (.100, a, .124, a, lambda q: np.stack([q * 0, np.sin(q), -np.cos(q)], -1))): q = [w(r0, a0, h), w(r1, a1, h), w(r1, a1, -h), w(r0, a0, -h)]; T = np.concatenate([np.stack([q[0], q[1], q[2]], 1), np.stack([q[0], q[2], q[3]], 1)]); m.tris(T, np.repeat(np.concatenate([nn(a)] * 2)[:, None], 3, 1), IRONL, METAL, solid=False)
    m.tube([(pin, .186, -.10), (-.024 * np.sign(pin), .186, -.10)], .012, IRONB, METAL, 8, solid=False); beam(m, (0, .190, -.108), (0, .112, .030), .020, .022, IRONL, None, .004, kind=METAL)

def well(m, rng):
    """Stone ring, a roof on two braced posts, a windlass with its rope and bucket."""
    first = len(m.P)
    for k, (y0, y1, r0, r1, n) in enumerate(((-.05, .24, .86, 1.24, 13), (.24, .55, .80, 1.12, 12), (.55, .84, .80, 1.12, 12), (.84, 1.0, .76, 1.20, 10))):
        for i in range(n):
            a0 = (i + (k % 2) * .5) * TAU / n; da = TAU / n; j = len(m.P); m.box((r1 - r0, y1 - y0 - .012, 1.0), tint([STN, STN2, STN][k % 3], rng, .84, 1.1), STONE, .022, pos=((r0 + r1) / 2 + rng.normal(0, .008), (y0 + y1) / 2, 0), solid=False, fine=True)
            R, t = m.stack[-1]
            def bend(p):
                q = (p - t) @ R; r = q[:, 0]; a = a0 + q[:, 2] * (da - .014 / np.maximum(r, .3)); return np.stack([r * np.cos(a), q[:, 1], r * np.sin(a)], 1) @ R.T + t
            # long stones need cutting before they can follow the curve
            P, N, S, G, Cc = m.P[j], m.N[j], m.S[j], m.G[j], m.C[j]; A = np.concatenate([N, S[..., None], G[..., None], Cc], 2); P, A = subdivide(P, A, lambda q: np.full(q.shape[:2], .36))
            m.P[j], m.N[j], m.S[j], m.G[j], m.C[j], m.K[j] = P, A[..., :3], A[..., 3], A[..., 4], A[..., 5:], np.full(len(P), STONE, float)
            loc = (m.N[j] @ R); mid = (m.P[j].reshape(-1, 3) - t) @ R; ang = (a0 + mid[:, 2] * da).reshape(-1, 3); m.N[j] = np.stack([loc[..., 0] * np.cos(ang) - loc[..., 2] * np.sin(ang), loc[..., 1], loc[..., 0] * np.sin(ang) + loc[..., 2] * np.cos(ang)], -1) @ R.T
            m.warp(bend, j)
    m.lathe([(1.24, -.05), (1.12, .3), (1.2, 1.0), (.76, 1.0), (.8, 0)], STN, STONE, 14); drop(m)
    for r, f in ((((1.19, -.05), (1.19, .236), (1.075, .240), (1.075, .846), (1.15, .850), (1.15, .975)), True), (((.905, -.05), (.905, .236), (.845, .240), (.845, .836), (.81, .850), (.81, .975)), False)): m.lathe(r, '#6e6350', STONE, 40, solid=False, crease=20); m.N[-1] = m.N[-1] * (1 if f else -1)          # mortar in the joints, or you see through them
    m.lathe([(.80, .30), (0, .30)], '#1d3a40', GLASS, 18, solid=False); m.lathe([(.82, .84), (.82, .28)], '#6d6354', STONE, 18, solid=False, flip=False)
    for s in (-1, 1):
        plank(m, (.14, 2.62, .14), WOODC, (s * 1.02, 1.31, 0), rng, .014, .2); m.box((.17, .10, .17), IRONB, METAL, .006, pos=(s * 1.02, 1.05, 0), fine=True, solid=False)
        for q in (-1, 1): beam(m, (s * 1.02, 2.08, q * .06), (s * 1.02, 2.50, q * .52), .07, .07)
        m.box((.12, .11, 1.86), WOODC, WOOD, .012, pos=(s * 1.02, 2.53, 0), fine=True, solid=False)
    y = 1.45
    m.tube([(-1.16, y, 0), (1.34, y, 0)], .022, IRONB, METAL, 8, solid=False); m.lathe([(0, -.78), (.095, -.78), (.095, .78), (0, .78)], WOODD, WOOD, 12, solid=False, crease=60); q = m.P.pop(); Rr, tt = m.stack[-1]; L = (q - tt) @ Rr; m.P.append(np.stack([L[..., 1], L[..., 0] + y, L[..., 2]], -1) @ Rr.T + tt); Nn = m.N[-1] @ Rr; m.N[-1] = np.stack([Nn[..., 1], Nn[..., 0], Nn[..., 2]], -1) @ Rr.T
    with m.at((.875, y, 0), yaw=180): ratchet(m, -.075)          # so the bucket stays where you leave it
    a = np.linspace(0, TAU * 9, 150); m.tube(np.stack([-.18 + a / a[-1] * .36, y + .113 * np.cos(a), .113 * np.sin(a)], 1), .018, ROPE, LAID, 6, solid=False)
    m.tube([(.18, y, .113), (.18, 1.20, .113)], .014, ROPE, LAID, 6, solid=False)
    with m.at((.18, .88, .113)): bucket(m, rng)
    rod(m, [(1.34, y, 0), (1.37, y, 0), (1.375, y - .03, .02), (1.375, y - .26, .20)], .014, IRONB, n=4); m.tube([(1.37, y - .27, .205), (1.55, y - .27, .205)], .021, WOODL, WOOD, 8, solid=False)
    for sz in (-1, 1):
        a, b, c, e = (-1.5, 2.45, sz * .98), (1.5, 2.45, sz * .98), (1.5, 3.12, 0), (-1.5, 3.12, 0)
        if sz < 0: a, b, c, e = b, a, e, c
        m.tiles(a, b, c, e, TERRA, rng, .24, .32)
        n = np.array((0, .82, sz * .57)); m.quad(b, a, e, c, WOODD, WOOD, -n, solid=False); m.quad(a, b, c, e, WOODD, WOOD, n); m.under(TERRA)
        for x in (-1.45, -.5, .5, 1.45):
            beam(m, (x, 2.395, sz * .98), (x, 3.06, 0), .06, .07)
        m.box((3.0, .10, .03), WOODC, WOOD, .008, pos=(0, 2.43, sz * .985), fine=True, solid=False)
    m.barrels((-1.56, 3.10, 0), (1.56, 3.10, 0), np.array((0, 0, 1.)), np.array((0, 1., 0)), TERRA2, np.random.default_rng(63), .115, .32, (-14, 194))
    weather(m, first)

def bucket(m, rng, water=False, bail=True):
    """Coopered pail; its bail stands up, with a wooden grip."""
    R = lambda y: .105 + .035 * y / .24; n = 12; j0 = len(m.P)
    for i in range(n):
        a0, a1 = i * TAU / n, (i + 1) * TAU / n; c = tint(OAK, rng, .8, 1.12); y1 = .24
        m.grid(lambda u, v: np.stack([(R(v * y1) - np.where((u < .1) | (u > .9), .003, 0)) * np.cos(a0 + (a1 - a0) * u), v * y1, (R(v * y1) - np.where((u < .1) | (u > .9), .003, 0)) * np.sin(a0 + (a1 - a0) * u)], -1), 3, 3, lambda V, c=c: c * (1 - .35 * np.exp(-((V[..., 1:2] - .0) / .06) ** 2)), WOOD, solid=False); face_out(m)
    m.lathe([(R(.24), .24), (R(.24) - .014, .24), (R(.03) - .014, .03), (0, .03)], mix(OAK, '#4a3a28', .4), WOOD, 24, solid=False, flip=False); m.lathe([(R(0), .002), (0, .002)], WOODC, WOOD, 12, solid=False, flip=True)
    for y in (.035, .165): band(m, R, y, y + .025, IRONB, 24, .004, lap=1.2)
    if bail:
        P = curve([(-.142, .20, 0), (-.150, .26, 0), (-.10, .33, 0), (0, .355, 0), (.10, .33, 0), (.150, .26, 0), (.142, .20, 0)], 6); m.tube(P, .0045, IRONB, METAL, 7, solid=False); Q = [p for p in P if abs(p[0]) < .052]; k = len(Q); m.tube(Q, [.0085, *[.0125 + .0015 * math.sin(math.pi * i / (k - 1)) for i in range(1, k - 1)], .0085], PINE, WOOD, 10, solid=False)
        for s in (-1, 1):
            with m.at((s * .1395, .205, 0), roll=-s * 8): m.box((.005, .078, .026), IRONB, METAL, .002, solid=False); nail(m, (s * .0025, -.026, 0), 0, s, .005, IRONL); m.tube(loop(.0085, 9, 'xy', (s * .003, .008, 0)), .0032, IRONL, METAL, 5, solid=False)
    if wet(m):
        r = own(rng); rusty(m, j0, .0, 30); stood(m, j0, .045); silt(m, -.084, -.084, .084, .084, r, .014, '', 9, .1, y=.0305)
        for i, a in enumerate(r.uniform(0, TAU, 5)): rust(m, 0, (.165, .035 + .13)[i % 2], .0012, r.uniform(.04, .09), .013, r, OAK, '#5d3a22'); onto(m, R, a)

def broom(m, rng, L=1.32):
    """A besom of birch twigs bound to an ash stick, standing on its head at the origin and going up +y."""
    r = own(rng); m.tube([(.003 * math.sin(q * 3), .30 + (L - .30) * q, .003 * math.sin(q * 5)) for q in np.linspace(0, 1, 9)], [.0135, *[.0140] * 7, .0115], '#a98a5e', WOOD, 9, solid=False)
    w = r.uniform(0, 60); v_ = np.array([0, .03, .22, .48, .72, .88, 1.]); R_ = np.array([.0, .086, .076, .055, .037, .023, .013]); Y_ = np.array([.030, .020, .10, .22, .33, .395, .41])          # the mass of them: ridge and hollow all round, no two alike
    def heap(a, v): f = 26 * a + 5 * noise(np.stack([np.cos(a) * 2.5 + w, v * 1.3, np.sin(a) * 2.5], -1)); d = .5 + .5 * np.cos(f); return np.interp(v, v_, R_) * (.80 + .20 * d + .10 * (noise(np.stack([np.cos(a) * 9 + w, v * 0, np.sin(a) * 9], -1)) - .5)), d
    def mass(u, v): a = -u * TAU; q, d = heap(a, v); return np.stack([q * np.cos(a), np.interp(v, v_, Y_), q * np.sin(a)], -1)
    m.grid(mass, 130, 6, '#ffffff', PLAIN, solid=False); T = local(m, -1); q = np.hypot(T[..., 0], T[..., 2]) / np.maximum(np.interp(T[..., 1], Y_[1:], R_[1:]), 1e-4); m.C[-1] = rgb('#33241a') + (rgb('#86653f') - rgb('#33241a')) * np.clip((q - .80) / .20, 0, 1)[..., None] * (.75 + .5 * noise(T * (90, 6, 90)))[..., None]; m.N[-1] = m.N[-1] * np.sign((m.N[-1] * ((T * (1, 0, 1)) @ m.stack[-1][0].T)).sum(-1, keepdims=True) + 1e-9)
    for i in range(84): a, q = r.uniform(0, TAU), r.uniform(.8, 1.12); m.tube([(.038 * C(a), .335, .038 * Sn(a)), (.062 * q * C(a), .20, .062 * q * Sn(a)), (.100 * q * C(a), r.uniform(.0, .035), .100 * q * Sn(a))], [.0030, .0026, .0010], tint('#7a5c3f', r, .7, 1.25), PLAIN, 4, solid=False)
    for y, k in ((.345, .040), (.265, .054)): [m.tube(loop(k - .0015 * j, 17, 'xz', (0, y + j * .0075, 0)), .0042, '#b79a68', CLOTH, 5, solid=False) for j in range(3)]

def boot(m, c, s=1.0, tip=0.0):
    """One rubber boot, its toe along +z, its mouth open. tip: how far it has fallen over, degrees."""
    if abs(tip) > 60: tip = math.copysign(87.6, tip)          # past that it goes right over, and rests on its sole's edge and its lip
    lie = .0520 * math.sin(math.radians(abs(tip)))
    with m.at((0, lie * s, 0), scale=s, roll=tip):
        o = dict(solid=False); rub = lambda P: rgb(c) * (.84 + .26 * noise(P * 25))[..., None]; dark = mix(c, '#101312', .55)
        S = np.array([(.2965, .0575, .2965, -.0575, .0573), (.262, .0577, .262, -.0577, .0563), (.225, .0572, .225, -.0572, .0548), (.180, .0552, .178, -.0548, .0505), (.150, .0552, .138, -.0532, .0476), (.130, .0588, .102, -.0545, .0468), (.1165, .0652, .068, -.0578, .0466), (.1075, .0735, .038, -.0585, .0462), (.1010, .0835, .0165, -.0500, .0456), (.0955, .0950, .0140, -.0150, .0452), (.0895, .1080, .0140, .0300, .0462), (.0825, .1220, .0140, .0750, .0482), (.0765, .1350, .0140, .1090, .0492), (.0715, .1480, .0140, .1330, .0484), (.0655, .1610, .0140, .1510, .0455), (.0570, .1735, .0140, .1660, .0400), (.0455, .1845, .0140, .1790, .0315), (.0320, .1925, .0140, .1885, .0205), (.0200, .1955, .0140, .1940, .0080), (.0140, .1960, .0140, .1960, .0004)])          # one skin, down the leg and out along the foot: the front or top of it (y, z), the back or sole (y, z), and half its width
        q = np.r_[0, 2, 3, 3.3, 3.6, 3.9, 4.2, 4.5, 4.8, 5.1, 5.5, 6, 6.5, 7, 8, 9, 10.5, 11.95, 12.05, 13, 14, 15, 16, 17, 19]; K = np.array([np.interp(q, range(20), k) for k in S.T]).T; K[2:-2] = K[2:-2] * .5 + .25 * np.array([np.interp(q[2:-2] - .5, range(20), k) + np.interp(q[2:-2] + .5, range(20), k) for k in S.T]).T; V = []
        t = np.linspace(TAU, 0, 21)
        for i, (y0, z0, y1, z1, w) in enumerate(K):
            f = np.clip((q[i] - 5) / 4, 0, 1); cs, sn = np.cos(t), np.sin(t); e = 1 - .38 * f * (sn > 0); k = np.sign(sn) * np.abs(sn) ** e; x = w * np.sign(cs) * np.abs(cs) ** (1 - .30 * f * (sn > 0))
            up = np.array([0, y0 - y1, z0 - z1]) / 2; L = np.linalg.norm(up) + 1e-9; cr = .0030 * np.exp(-((q[i] - 4.1) / 1.0) ** 2) * np.sin(q[i] * 10.5 + .9 * np.cos(t)) * (.20 + .80 * np.clip(-sn, 0, 1)) + .0013 * (q[i] > 12)          # creased where it bends; a second thickness over the toes
            V.append(np.stack([x * (1 + cr / w), (y0 + y1) / 2 - k * up[1] * (1 + cr / L), (z0 + z1) / 2 - k * up[2] * (1 + cr / L)], 1))
        V[-1][:] = V[-1].mean(0); V = [np.stack([r * np.cos(t), t * 0 + y, -r * np.sin(t)], 1) for r, y in ((.0535, .3175), (.0585, .3198), (.0607, .3155), (.0603, .2995))] + V; skin(m, V, rub, crease=50, tone=np.where(np.arange(len(V) - 1) < 4, .48, 1.)[:, None, None])
        b = V[4 + int(np.argmax(q > 12))]; b = b[(b[:, 1] > .030)]; b = b[np.argsort(np.arctan2(b[:, 0], b[:, 1] - .03))]; m.tube(b + (0, .0004, -.0006), .0016, dark, METAL, 4, **o)          # the toe cap's edge
        hoop = lambda r, y: np.stack([r * np.cos(t), t * 0 + y, -r * np.sin(t)], 1); skin(m, [hoop(*k) for k in ((.0001, .075), (.0370, .085), (.0480, .19), (.0522, .30), (.0535, .3175))], mix(c, '#101312', .80), CLOTH, 50)
        a = np.linspace(0, TAU, 31); z = .0685 + np.sin(a) * .1335; hw = lambda z: np.interp(z, [-.0650, -.0635, -.058, -.048, -.030, 0, .04, .075, .11, .140, .162, .180, .192, .199, .202], [0, .012, .0265, .0390, .0475, .0480, .0465, .0495, .0520, .0510, .0455, .0350, .0225, .0110, 0]); O_ = np.stack([np.sign(np.cos(a)) * hw(z), a * 0, z], 1); O_[-1] = O_[0]
        def rim(d, y, keep=None): z = O_[:, 2] if keep is None else np.clip(O_[:, 2], *keep); x = np.minimum(np.abs(O_[:, 0]), hw(z)) * np.sign(O_[:, 0]); mid = .0685 if keep is None else sum(keep) / 2; return np.stack([x * (1 - d / .05), a * 0 + y, z - d * np.sign(z - mid) * np.minimum(np.abs(z - mid) / .03, 1)], 1)[::-1]
        k = np.asarray(rgb('#8d8168')); toe = lambda v: v + np.stack([v[:, 0] * 0, .006 * np.clip((v[:, 2] - .135) / .067, 0, 1) ** 2, v[:, 0] * 0], 1)
        skin(m, [toe(x) for x in (rim(.004, .0125) * (0, 1, 1), rim(.004, .0125), rim(.0010, .0135), rim(.0010, .0180), rim(-.0008, .0190), rim(-.0010, .0310), rim(.0002, .0345), rim(.0030, .0362), rim(.0110, .0350))], k, CLOTH, 50, np.array([.55, .6, .85, .62, 1, 1.03, 1.1, .9])[:, None, None])          # the band that laps up round the foot
        for z0, z1, bars in ((-.065, -.008, 4), (.050, .202, 9)):          # a block under the heel and one under the ball of the foot, an arch between them, and bars across both to grip with
            z = [(z0, z1)] * 4; v = [toe(rim(d, y, e)) for d, y, e in zip((.0060, .0035, .0022, .0022), (.0040, .0040, .0048, .0130), z)]; skin(m, [v[0] * 0 + v[0].mean(0)] + v, k, CLOTH, 50, np.array([.42, .5, .55, .66])[:, None, None])
            for i in range(bars):
                z = z0 + .0125 + (z1 - z0 - .024) * i / (bars - 1) if bars < 5 else z0 + .0085 + i * .0162; w = min(hw(z - .004), hw(z + .004)) - .0030; m.box((w * 2, .0046, .0078), k * .58, CLOTH, 0, pos=(0, .0023 + .006 * np.clip((z - .135) / .067, 0, 1) ** 2, z), **o)
        for e in (-1, 1): strap(m, [(e * .0574, .258, 0), (e * .0586, .284, 0), (e * .0628, .300, 0), (e * .0632, .328, 0), (e * .0585, .3385, 0), (e * .0535, .329, 0), (e * .0505, .300, 0)], .017, (0, 0, 1), dark, .0026, CLOTH, 2); m.box((.0026, .0040, .0180), dark, CLOTH, 0, pos=(e * .0588, .262, 0), **o)          # loops to pull it on by

def carboy(m, rng, s=1.0):
    """A great green bottle in a jacket of split willow, corked."""
    with m.at(scale=s):
        m.lathe([(.158, .24), (.150, .285), (.118, .335), (.070, .372), (.038, .398), (.031, .420), (.031, .470), (.037, .473), (.037, .486), (.030, .488)], '#3f6a50', METAL, 28, solid=False); m.lathe([(.0245, .47), (.026, .512), (0, .514)], '#b08a5a', CLOTH, 12, solid=False)
        def f(u, v): t = u * TAU; y = .004 + v * .250; r = np.interp(y, [0, .02, .06, .15, .25], [.130, .150, .162, .170, .163]); i = np.round(v * 24).astype(int); return np.stack([(r + .0042 * np.sin(t * 13 + math.pi * (i % 2))) * np.cos(t), y + .001 * np.sin(t * 26), (r + .0042 * np.sin(t * 13 + math.pi * (i % 2))) * np.sin(t)], -1)
        m.grid(f, 52, 24, lambda V: rgb('#a98653') * (.70 + .5 * noise(V * (30, 90, 30)))[..., None], CLOTH, solid=False, flat=True); point_out(m, (0, .13, 0)); a = np.linspace(0, TAU, 53); m.tube(np.stack([.166 * np.cos(a), .256 + .004 * np.sin(a * 13), .166 * np.sin(a)], 1), .009, '#8f6d40', LAID, 6, solid=False)
        for q in (0, math.pi): m.tube(curve([(.168 * C(q), .235, .168 * Sn(q) - .05), (.205 * C(q), .285, -.022), (.205 * C(q), .285, .022), (.168 * C(q), .235, .05)], 4), .0085, '#8f6d40', LAID, 6, solid=False)

def dustpan(m, c='#7d3b34'):
    """Folded out of one sheet: a lip that runs down to nothing, sides that rise to the back, a wired edge, a turned handle in a socket."""
    W = lambda v: .135 - .020 * v; H = lambda v: .003 + .056 * np.sin(np.clip(v / .75, 0, 1) * math.pi / 2) ** 2          # v from the lip to the back
    prof = lambda u, v: np.where(np.abs(u) < .84, u / .84 * W(v), np.sign(u) * (W(v) + (np.abs(u) - .84) / .16 * .006 * v)); rise = lambda u, v: np.clip((np.abs(u) - .84) / .16, 0, 1) * H(v) + .003 * (1 - v)
    for up in (1, -1):
        m.grid(lambda u, v: np.stack([prof(u * 2 - 1, v), rise(u * 2 - 1, v) + (.0011 if up > 0 else -.0011), .175 - .205 * v], -1), 25, 6, tint(c, own(np.random.default_rng(5)), .97, 1.0) if up > 0 else mix(c, '#2a1614', .35), METAL, solid=False); m.N[-1] = m.N[-1] * np.sign((m.N[-1] @ m.stack[-1][0][:, 1])[..., None] * up + 1e-6)
    v = np.linspace(0, 1, 9)
    with m.at((0, 0, -.030)): m.box((2 * W(1.) + .010, H(1.) + .002, .0026), c, METAL, 0, pos=(0, H(1.) / 2, 0), fine=True, solid=False)
    e = np.concatenate([np.stack([-(W(v) + .006 * v), H(v) + .003 * (1 - v), .175 - .205 * v], 1), np.stack([W(v) + .006 * v, H(v) + .003 * (1 - v), .175 - .205 * v], 1)[::-1]]); m.tube(e, .0030, mix(c, '#d0c4b0', .12), METAL, 6, solid=False)
    m.tube([(0, .036, -.0312), (0, .040, -.050), (0, .046, -.078)], [.0150, .0125, .0110], c, METAL, 14, solid=False); m.tube([(0, .045, -.074), (0, .048, -.095), (0, .053, -.130), (0, .056, -.165), (0, .058, -.186), (0, .0585, -.192)], [.0085, .0100, .0118, .0112, .0125, .0050], '#8a5a36', WOOD, 12, solid=False); m.tube(loop(.0040, 11, 'yz', (0, .0585, -.1950)), .0013, IRONB, METAL, 5, solid=False); m.tube(loop(.0105, 17, 'xy', (0, .0505, -.1950)), .0016, IRONB, METAL, 6, solid=False)          # hung up by a ring in an eye

def nook(m, rng, kind='blue'):
    """What lives under the stairs, its back to z = 0 and about .8 wide: a broom for everybody, and then whatever was theirs."""
    r = own(rng)
    with m.at((.32, .0, .235), pitch=-9.5, roll=r.uniform(-3, 3)): broom(m, r)
    if kind == 'blue':                                        # a family's boots by size, and an umbrella
        for x, s, c in ((-.36, 1.0, '#33453d'), (-.12, .84, '#8f3f38'), (.08, .62, '#c79a3a')):
            for q in (-1, 1):
                fell = 78 if s < .7 and q > 0 else 0
                with m.at((x + q * .052 * s + (.03 if fell else 0), .001, .14 + r.uniform(-.015, .02) + (.27 if fell else 0)), yaw=r.normal(0, 7)): boot(m, c, s, -fell)
    elif kind == 'apothecary':
        with m.at((-.20, 0, .22)): carboy(m, r)
        with m.at((.09, 0, .34)): carboy(m, r, .62)
    elif kind == 'school':                                    # the football, and a hoop
        with m.at((-.22, 0, .26)):
            tilt = np.array([[.80, -.36, .48], [.0, .80, .60], [-.60, -.48, .64]]); at = lambda x, r=.1102: norm(np.asarray(x, float) @ tilt) * r + (0, .109, 0)
            m.ball(.110, '#74452a', CLOTH, (0, .109, 0), seg=28, rings=18, solid=False); q = np.linspace(-1, 1, 9)
            for a in range(3):                                # eighteen strips of hide, three to a side, each side laid across the next; and the mouth it was blown up by, laced shut
                for s in (-1, 1):
                    for v in (-1, -1 / 3, 1 / 3): p = np.zeros((9, 3)); p[:, a], p[:, (a + 1) % 3], p[:, (a + 2) % 3] = s, q, v; m.tube(at(p), .0013, '#33200f', CLOTH, 4, solid=False)
            for a in range(3):
                for s in (-1, 1): p = np.zeros((9, 3)); p[:, a], p[:, (a + 1) % 3], p[:, (a + 2) % 3] = s, q, 1; m.tube(at(p), .0013, '#33200f', CLOTH, 4, solid=False)
            m.tube(at([(0, 1, q_) for q_ in (-.42, 0, .42)]), .0016, '#1d120a', CLOTH, 4, solid=False)
            for k in range(6): z = -.36 + k * .144; m.tube(at([(-.13, 1, z), (0, 1, z + .03), (.13, 1, z + .06)], .1118), .0018, '#c9b48c', CLOTH, 5, solid=False)
        with m.at((-.02, .345, .085), pitch=-11): m.tube(loop(.33, 41, 'xy'), .0125, '#b5523f', PAINT, 8, solid=False)
    else:
        with m.at((-.24, 0, .24), yaw=30): bucket(m, r)
        with m.at((-.02, .034, .20), yaw=12): dustpan(m)       # lying on the drift
    if wet(m): silt(m, -.46, .0, .50, .50, r, .030, 'b', 12, .34)

def crane(m, rng):
    """The quay crane: a braced post that turns in an iron collar, a jib, a geared winch."""
    m.box((1.7, .30, 1.7), STN2, STONE, .05, pos=(0, .12, 0)); m.box((1.3, .22, 1.3), STN, STONE, .04, pos=(0, .36, 0)); m.lathe([(.38, .46), (.38, .52), (.30, .54), (.30, .60), (.24, .62)], IRONB, METAL, 18, solid=False)
    m.box((.30, 4.4, .30), '#7d6a55', DEAD, .03, pos=(0, 2.68, 0), fine=True)
    for y in (.80, 2.2, 4.0, 4.72): m.box((.325, .09, .325), IRONB, METAL, .008, pos=(0, y, 0), fine=True, solid=False)
    foot, tip = np.array([0, 3.05, .10]), np.array([0, 6.30, 4.10]); d = tip - foot; L = np.linalg.norm(d); el = math.degrees(math.atan2(d[1], d[2]))
    with m.at((foot + tip) / 2, pitch=-el):
        m.box((.22, .24, L + .2), '#8a7459', DEAD, .022, fine=True)
        for z in (-L / 2 + .15, 0, L / 2 - .2): m.box((.24, .26, .08), IRONB, METAL, .008, pos=(0, 0, z), fine=True, solid=False)
    for s in (-1, 1): m.tube([(s * .17, 4.78, 0), (s * .10, 6.22, 3.95)], .018, IRONB, METAL, 7, solid=False); m.tube([(s * .17, 4.78, -.05), (s * .165, .80, -.165)], .018, IRONB, METAL, 7, solid=False)      # stays
    m.lathe([(.19, 4.88), (.17, 4.96), (.05, 5.02), (0, 5.03)], IRONB, METAL, 12, solid=False)
    with m.at((0, 1.42, .34)):                                # winch
        for s in (-1, 1):                                     # cast cheeks: a back plate, two arms and a boss, and a bracket for the pinion
            x = s * .30; m.box((.055, .70, .035), IRONB, METAL, .008, pos=(x, 0, -.172), fine=True, solid=False)
            for y in (-.30, .30): rod(m, [(x, y, -.17), (x, y * .62, -.10), (x, y * .16, .0)], .024, IRONB, n=5)
            rod(m, [(x, -.26, -.17), (x, -.20, .05), (x, -.10, .25), (x, -.04, .33)], .019, IRONB, n=5); beam(m, (x, 0, 0), (x, -.02, .33), .034, .040, IRONB, None, .006, kind=METAL)
            for p, q in (((0, 0), .062), ((-.02, .33), .042)):
                with m.at((x, *p), roll=90): m.lathe([(0, -.036), (q * .8, -.036), (q, -.028), (q, .028), (q * .8, .036), (0, .036)], IRONB, METAL, 18, solid=False)
            for y in (-.31, .31): nail(m, (x, y, -.153), 2, 1, .014)
        with m.at(roll=90):
            m.lathe([(0, -.26), (.13, -.26), (.13, -.23), (.085, -.22), (.085, .22), (.13, .23), (.13, .26), (0, .26)], WOODC, WOOD, 16, solid=False); m.tube([(0, -.46, 0), (0, .46, 0)], .022, IRONL, METAL, 8, solid=False)
            gear(m, .25, .05, 28, (0, -.36, 0))
        with m.at((-.364, 0, 0)): ratchet(m, .064)          # on the drum's other end
        a = np.linspace(0, TAU * 11, 180); m.tube(np.stack([-.19 + a / a[-1] * .38, .105 * np.cos(a), .105 * np.sin(a)], 1), .016, ROPE, LAID, 5, solid=False)
        with m.at((.36, -.02, .33), roll=90): gear(m, .085, .06, 10, (0, 0, 0))
        m.tube([(-.36, -.02, .33), (.52, -.02, .33)], .017, IRONL, METAL, 7, solid=False); rod(m, [(.52, -.02, .33), (.535, -.02, .34), (.54, .06, .42), (.54, .20, .56)], .014, IRONB, n=4); m.tube([(.54, .20, .56), (.74, .20, .56)], .022, WOODL, WOOD, 8, solid=False)
    sheave = tip + (0, -.30, .10); lead = np.array([0, 3.09, .61])          # the rope runs up under the jib, over two wheels
    for s in (-1, 1): m.box((.018, .44, .22), IRONB, METAL, .004, pos=sheave + (s * .06, .10, 0), solid=False); m.box((.018, .36, .16), IRONB, METAL, .004, pos=lead + (s * .06, .10, 0), solid=False)
    with m.at(lead, roll=90): m.lathe([(0, -.03), (.10, -.03), (.10, -.02), (.08, 0), (.10, .02), (.10, .03), (0, .03)], IRONL, METAL, 18, solid=False)
    with m.at(sheave, roll=90): m.lathe([(0, -.03), (.13, -.03), (.13, -.02), (.10, 0), (.13, .02), (.13, .03), (0, .03)], IRONL, METAL, 18, solid=False)
    m.tube([(0, 1.42, .445), (0, 3.09, .515), (0, 3.155, .543), tuple(sheave + (0, .080, -.080)), tuple(sheave + (0, .115, 0)), tuple(sheave + (0, .080, .080)), tuple(sheave + (0, 0, .115))], .016, ROPE, LAID, 6, solid=False); hook = np.array([0, 3.62, sheave[2] + .045]); q = np.linspace(0, math.pi, 13)          # down, round the wheel in the block, and back up to an eye under the jib: so the winch lifts half the load
    m.tube([tuple(sheave + (0, 0, .115)), *[tuple(hook + (0, .05 - .070 * math.sin(k), .070 * math.cos(k))) for k in q], tuple(sheave + (0, -.185, -.028))], .016, ROPE, LAID, 6, solid=False); m.tube(loop(.026, 13, 'yz', tuple(sheave + (0, -.200, -.028))), .009, IRONB, METAL, 6, solid=False)
    for s in (-1, 1): m.box((.014, .11, .045), IRONB, METAL, .003, pos=sheave + (s * .058, -.165, -.028), solid=False)
    m.tube([tuple(sheave + (-.068, -.200, -.028)), tuple(sheave + (.068, -.200, -.028))], .010, IRONB, METAL, 8, solid=False)
    with m.at(hook):
        for s in (-1, 1): m.box((.014, .24, .12), IRONB, METAL, .004, pos=(s * .045, .06, 0), solid=False)
        with m.at((0, .05, 0), roll=90): m.lathe([(0, -.03), (.075, -.03), (.06, 0), (.075, .03), (0, .03)], IRONL, METAL, 14, solid=False)
        m.tube([(-.062, .05, 0), (.062, .05, 0)], .015, IRONL, METAL, 9, solid=False); m.box((.10, .034, .07), IRONB, METAL, .006, pos=(0, .160, 0), fine=True, solid=False); m.box((.10, .040, .07), IRONB, METAL, .006, pos=(0, -.050, 0), fine=True, solid=False)          # axle, crosshead and the yoke the hook turns in
        for s in (-1, 1):
            for y in (.160, -.050, .05): nail(m, (s * .052, y, 0), 0, s, .011 if y != .05 else .019)
        rod(m, [(0, -.06, 0), (0, -.13, 0), (0, -.17, .05), (0, -.24, .045), (0, -.265, -.01), (0, -.23, -.06)], [*[.016] * 12, *[.018] * 8, *[.014] * 10, .006][:31], IRONB, seg=8, n=6)
    top = hook + (0, -.255, 0); cr = np.array([0, 2.42, hook[2]])                     # a crate, slung
    for sx in (-1, 1):
        for sz in (-1, 1): m.tube([tuple(top), tuple(cr + (sx * .325, .64, sz * .325)), tuple(cr + (sx * .325, -.012, sz * .30)), tuple(cr + (0, -.014, 0))], .012, ROPE, LAID, 6, solid=False)
    with m.at(cr, yaw=0): crate(m, rng, lid=True, hung=True)

def gear(m, r, w, n, pos):
    """Teeth and all; axle along y."""
    with m.at(pos):
        m.lathe([(r * .82, -w / 2), (r, -w / 2), (r, w / 2), (r * .82, w / 2), (r * .82, -w / 2)], IRONL, METAL, n, solid=False); m.lathe([(0, -w * .7), (r * .22, -w * .7), (r * .22, w * .7), (0, w * .7)], IRONL, METAL, 12, solid=False)
        for i in range(n):
            with m.at(yaw=i * 360 / n): m.box((.03, w, r * 3.2 / n), IRONL, METAL, 0, pos=(r + .008, 0, 0), solid=False)
        for i in range(5):
            with m.at(yaw=i * 72): m.box((r * .70, w * .5, .03), IRONL, METAL, .005, pos=(r * .52, 0, 0), fine=True, solid=False)



# ---- home ----
def workbench(m, rng, W=2.6, D=.8, H=.945):
    """A boatbuilder's: thick beech planks scarred by thirty winters, a vice, a rack of tools along the front rail. Things are put down at H."""
    r = own(rng); top = '#b08858'
    for i in range(4): plank(m, (W, .06, D / 4 - .003), top, (0, H - .03, -D / 2 + (i + .5) * D / 4), rng, .010, .008, solid=False)          # planed true: what's spilt on it lies on top
    for x in (-1, 1): m.box((.038, .052, D - .02), OAK, WOOD, .006, pos=(x * (W / 2 + .018), H - .034, 0), solid=False, fine=True); [m.box((.004, .018, .018), WOODD, WOOD, 0, pos=(x * (W / 2 + .038), H - .034, z), solid=False) for z in (-.28, 0, .28)]          # cleated ends
    with m.at((0, H + .0009, 0), pitch=-90):                     # what thirty years leaves on it
        cx = lambda n, x0, x1: [stroke(m, [(x, y), (x + r.normal(0, .02), y + r.uniform(.06, .2))], .0014, .0002, '#4a3420') for x, y in zip(r.uniform(x0, x1, n), r.uniform(-.36, .16, n))]; cx(16, .1, 1.15); [stroke(m, [(x, -.37), (x + .003, -.37 + r.uniform(.02, .07))], .0022, .0003, '#2f2115') for x in r.uniform(-1.0, .3, 9)]
        for x, y, q, c, k in ((-.40, .20, .050, '#7f3b33', .72), (.93, -.18, .042, '#2f5a78', .75), (.30, .28, .035, '#d8cdb0', .62), (-.98, -.05, .06, '#33291f', .55)): blot(m, x, y, q, .0003 + .0001 * k, mix(top, c, k), r, 15, 4, .18)
        for x, y, q in ((.62, .12, .052), (-.13, -.24, .041)): a = np.linspace(0, TAU * .93, 22); stroke(m, [(x + q * C(t), y + q * Sn(t)) for t in a], .0040, .0005, mix(top, '#4a3420', .62), 1)          # a tin stood here
        for i in range(5): a = np.linspace(0, TAU, 11); x, y = -.86 + i * .17, -.30; m.tris([[(x, y, .0004), (x + .010 * C(p), y + .010 * Sn(p), .0004), (x + .010 * C(q), y + .010 * Sn(q), .0004)] for p, q in zip(a, a[1:])], np.tile((0., 0., 1.), (10, 3, 1)), '#1d140d', PLAIN, solid=False)          # dog holes
    m.box((W, .06, D), WOODL, WOOD, pos=(0, H - .03, 0)); drop(m)
    x1, z1 = W / 2 - .16, D / 2 - .09
    for x in (-x1, x1):
        for z in (-z1, z1): m.box((.095, H - .06, .095), OAK, WOOD, .010, pos=(x, (H - .06) / 2, z), fine=True)
        for y in (.26, H - .13): m.box((.05, .11, 2 * z1 - .09), OAK, WOOD, .007, pos=(x, y, 0), fine=True, solid=False)
        for z in (-z1, z1):
            with m.at((x, .26, z + math.copysign(.048, z)), pitch=0 if z > 0 else 180): m.box((.028, .028, .012), WOODL, WOOD, .004, fine=True, solid=False)       # the pegs of the joints
    for z in (-z1, z1): m.box((2 * x1 - .09, .11, .04), OAK, WOOD, .007, pos=(0, H - .13, z), fine=True, solid=False)
    for i in range(3): plank(m, (2 * x1 + .06, .024, .19), PINE, (0, .33, -.21 + i * .205), rng, .006, .2, solid=False)
    m.box((2 * x1, .03, .62), WOODL, WOOD, pos=(0, .33, 0)); drop(m)
    with m.at((-W / 2 + .42, H - .10, D / 2)):                 # a vice
        for z in (-.012, .085): m.box((.22, .14, .040), OAK, WOOD, .008, pos=(0, 0, z), fine=True, solid=False)
        m.box((.20, .10, .006), IRONL, METAL, .002, pos=(0, .012, .0635), solid=False); m.tube([(0, -.02, -.05), (0, -.02, .135)], .014, IRONL, METAL, 12, solid=False); m.lathe([(0, 0)], IRONL) if False else None
        with m.at((0, -.02, .105), pitch=90): m.lathe([(.034, 0), (.034, .008), (.020, .014), (.021, .046), (.012, .052), (0, .052)], IRONB, METAL, 16, solid=False)
        m.tube([(-.10, .032, .140), (.10, -.072, .140)], .0075, IRONL, METAL, 9, solid=False); [m.ball(.0125, IRONL, METAL, p, seg=9, rings=6, solid=False) for p in ((-.10, .032, .140), (.10, -.072, .140))]
    zr = z1 + .020; yr = H - .108                               # a slotted strip along the rail, and what lives in it
    for z, t in ((zr + .042, .012),): m.box((1.16, .034, t), PINE, WOOD, .003, pos=(.40, yr, z), fine=True, solid=False)
    for x in (-.16, .22, .60, .96): m.box((.016, .034, .036), PINE, WOOD, 0, pos=(x, yr, zr + .018), solid=False)
    def tool(x, c, L, w, hh=.105, blade=None, tip=.0):
        with m.at((x, yr, zr + .019), roll=r.normal(0, 1.6)):
            turned(m, [(0, hh * .72), (.010, hh * .70), (.0145, hh * .55), (.0135, hh * .35), (.0110, hh * .15), (.0125, .018), (.0090, .017)], c, 12, solid=False); m.lathe([(.0095, .017), (.0095, .002), (.0045, -.004)], BRASS, METAL, 10, solid=False); m.tube([(0, 0, 0), (0, -L * .35, 0)], .0042, IRONL, METAL, 7, solid=False)
            if blade: strap(m, [(0, -L * .30, 0), (0, -L * .40, 0), (0, -L * .985, 0), (0, -L, .0012)], [.008, w, w, w], (1, 0, 0), '#8d9294', .0032, METAL, 1)
            else: m.tube([(0, -L * .35, 0), (0, -L * .93, 0), (0, -L, 0)], [.0040, .0036, tip], '#8d9294', METAL, 7, solid=False)
    for i, (x, c, L, w, b_) in enumerate(((-.10, '#a5452f', .20, .030, 1), (-.03, '#a5452f', .19, .022, 1), (.035, '#a5452f', .18, .015, 1), (.10, '#a5452f', .17, .009, 1), (.29, '#c39a4a', .17, 0, 0), (.36, '#c39a4a', .13, 0, 0), (.43, '#4a3022', .09, 0, 0), (.50, '#4a3022', .15, .018, 1))): tool(x, c, L, w, .125 - .004 * i, b_)          # chisels by width, screwdrivers, an awl, a file
    with m.at((.70, yr + .017, zr + .020), roll=0): m.box((.110, .026, .024), '#5c6266', METAL, .005, pos=(0, .012, 0), fine=True, solid=False); m.lathe([(0, 0), (.014, 0), (.013, .022), (.010, .024)], '#5c6266', METAL, 12, solid=False); m.stack[-1]; strap(m, [(0, .024, 0), (0, -.10, .002), (0, -.24, .004), (0, -.29, .004)], [.020, .017, .024, .027], (1, 0, 0), '#b98f5e', .017, WOOD, 4); m.tube([(-.055, .012, 0), (-.068, .012, 0)], [.013, .015], '#5c6266', METAL, 12, solid=False)          # a hammer, by its head
    with m.at((.905, yr - .012, zr + .062), roll=-90 - 3):         # a handsaw on a nail
        m.tris([[(.03, -.055, 0), (.40, -.022, 0), (.40, .030, 0)], [(.03, -.055, 0), (.40, .030, 0), (.03, .045, 0)]], np.tile((0., 0., 1.), (2, 3, 1)), '#8d9294', METAL, solid=False); m.tris([[(.03, -.055, -.0012), (.40, .030, -.0012), (.40, -.022, -.0012)], [(.03, -.055, -.0012), (.03, .045, -.0012), (.40, .030, -.0012)]], np.tile((0., 0., -1.), (2, 3, 1)), '#8d9294', METAL, solid=False)
        m.tris([[(.05 + i * .0117, -.0532 + i * .00104, -.0006), (.0617 + i * .0117, -.0522 + i * .00104, -.0006), (.0535 + i * .0117, -.0582 + i * .00104, -.0006)] for i in range(29)] * 2, np.concatenate([np.tile((0., 0., q), (29, 3, 1)) for q in (1, -1)]), '#8d9294', METAL, solid=False)
        q = curve([(.050, -.050, 0), (.012, -.064, 0), (-.045, -.050, 0), (-.058, -.010, 0), (-.040, .036, 0), (.004, .052, 0), (.050, .044, 0), (.030, .010, 0), (.050, -.050, 0)], 4); strap(m, [q[i] for i in range(len(q))], .019, (0, 0, 1), '#8a5a36', .021, WOOD); [m.ball(.006, BRASS, METAL, (.044, y, .010), .5, 8, 4, solid=False) for y in (-.036, .036)]
        nail(m, (-.012, -.004, -.004), 2, 1, .006, IRONB); m.tube([(-.018, .0, -.036), (-.018, .0, .012)], .003, IRONB, METAL, 6, solid=False)
    for i in range(9):                                       # shavings where the plane threw them
        x, z = r.uniform(-.40, .30), r.uniform(-.02, .26); q = r.uniform(0, TAU); a = np.linspace(0, r.uniform(5, 11), 15); k = r.uniform(.010, .017); y = .3425 + k * 1.05
        with m.at((x, y, z), yaw=math.degrees(q)): strap(m, [(b_ * .0035, k * (1 - b_ * .028) * C(b_ - 1.6), k * (1 - b_ * .028) * Sn(b_ - 1.6)) for b_ in a], .015, (1, 0, 0), tint('#d9b27c', r, .9, 1.1), .0006, PLAIN)
    with m.at((.75, .342, 0)): crate(m, rng, .34, lid=False)
    with m.at((-.55, .342, .05)): ropecoil(m, .15, 7, .013, rng)
    with m.at((-.05, .342, -.10)): bucket(m, rng)

def bookflat(m, rng, h, t, d=.15):
    with m.at((-h / 2, 0, 0), roll=-90): 
        with m.at((-t, 0, 0)): book(m, rng, h, t, d)

def wall_shelf(m, rng, L=3.6, ys=(.95, 1.45, 1.95), D=.36, foot=True):
    """Back against z = 0, reaching out along +z."""
    for y in ys:
        for k in range(2): plank(m, (L, .028, D / 2 - .002), WOODL, (0, y, D * (k + .5) / 2), rng, .006, .05, solid=False)
        m.box((L, .028, D), WOODL, WOOD, pos=(0, y, D / 2)); drop(m); m.box((L, .04, .012), WOODC, WOOD, .003, pos=(0, y - .008, D + .004), fine=True, solid=False)
    for x in (-L / 2 + .02, 0, L / 2 - .02):
        plank(m, (.036, ys[-1] + .16, .05), WOODC, (x, (ys[-1] + .16) / 2, .028), rng, .006, 0, solid=False); plank(m, (.036, ys[-1] + .02, .045), WOODC, (x, (ys[-1] + .02) / 2 - .01, D - .03), rng, .006, 0, solid=False)
        for y in ys: m.box((.030, .045, D - .08), WOODC, WOOD, .004, pos=(x, y - .037, D / 2), fine=True, solid=False)
    m.box((L, .07, .02), WOODC, WOOD, .005, pos=(0, ys[-1] + .12, .012), fine=True, solid=False)

def patch(m, r, a, y, w, h, color, kind=METAL, n=14, oval=True, up=.0008):
    """A bit of printing on the side of a cylinder: an oval or a strip, w round it and h high."""
    q = np.linspace(0, TAU, n + 1) if oval else np.radians([45, 135, 225, 315, 405]); k = 1 if oval else math.sqrt(2); x, z = np.cos(q) * w / 2 * k, y + np.sin(q) * h / 2 * k; R = r + up; at_ = lambda x, z: (R * np.sin(a + x / R), z, R * np.cos(a + x / R)); nn = lambda x: (np.sin(a + x / R), 0, np.cos(a + x / R))
    m.tris([[at_(0, y), at_(x[i], z[i]), at_(x[i + 1], z[i + 1])] for i in range(len(q) - 1)], [[nn(0), nn(x[i]), nn(x[i + 1])] for i in range(len(q) - 1)], color, kind, solid=False)

def tin(m, rng):
    """A grocer's tin: rolled seams, a printed label going round it, and a lid that has been levered off a few times."""
    j0 = len(m.P); r, h = rng.uniform(.055, .08), rng.uniform(.10, .19); c = rng.choice(['#a8433a', '#3a5f73', '#a8793a', '#56714f', '#cfc0a0']); c2 = '#ddd2b8' if c != '#cfc0a0' else '#8f3f38'; o = dict(solid=False); dk = np.asarray(rgb(c)) * .55
    m.lathe([(0, 0), (r - .001, 0), (r + .0018, .0022), (r + .0018, .0048), (r, .007), (r, h - .024)], tint(c, rng, .9, 1), METAL, 30, **o)
    m.lathe([(r + .0006, h * .20), (r + .0006, h * .70)], c2, METAL, 30, **o)
    for y in (.215, .245, .655, .685): m.lathe([(r + .0010, h * y - .0012), (r + .0010, h * y + .0012)], dk, METAL, 30, **o)
    for a in (rng.uniform(0, TAU),):
        for b in (0, math.pi):
            w = min(r * 1.05, h * .36); patch(m, r + .0006, a + b, h * .46, w, h * .30, dk, n=20); patch(m, r + .0010, a + b, h * .46, w * .88, h * .30 - w * .12, c2, n=20)
            kind_ = int(rng.integers(3))
            for i, x in enumerate((-.22, 0, .22) if kind_ == 0 else (0,)): patch(m, r + .0014, a + b + x * w / r, h * (.44 + .03 * (i == 1)), w * (.20 if kind_ == 0 else .34), h * (.13 if kind_ < 2 else .07), c, n=12)
        for k in range(3): patch(m, r + .0010, a + math.pi / 2, h * (.55 - .07 * k), r * (.9 - .22 * k), .0030 if k else .0052, dk, oval=False)
    with m.at((0, h - .024, 0), roll=rng.normal(0, .8)): m.lathe([(r + .001, 0), (r + .0034, .0005), (r + .0034, .019), (r + .001, .0225), (r - .004, .0225), (r - .007, .0200), (r * .5, .0205), (0, .0205)], tint(c, rng, .74, .84), METAL, 30, **o)
    g = np.random.default_rng(int(r * 1e9)); wt = wet(m)
    for i in range(9 if wt else 4):                          # rust begins at the seams
        k = i % 3; j = len(m.P); big = g.uniform(.007, .015) * (1.4 if wt else 1); blot(m, 0, max(.012, big * 1.36 + .002) if k else h - .033, big, .0016, mix('#6d4428', c, g.uniform(0, .25)), g, 11, 3, .34); onto(m, lambda y: r + 0 * y, g.uniform(0, TAU), j=j)



def woven(P): return (.84 + .30 * fbm(P * 9 + 3.7, 3))[..., None] * np.ones(3)
def fabric(m, M, t, c, under=None):
    """Cloth with a thickness, laid along the points M[i][j]; its right side is the one from which i runs to the right of j. c, under: one colour, or one a cell."""
    M = np.asarray(M, float); n = norm(np.cross(np.gradient(M, axis=1), np.gradient(M, axis=0))) * np.asarray(t) / 2; full = lambda x: np.broadcast_to(x, (len(M) - 1, M.shape[1] - 1, 3))
    ring = lambda a: np.concatenate([M + n * a, (M - n * a)[:, ::-1], (M + n * a)[:, :1]], 1); V = np.concatenate([ring(0)[:1], ring(1), ring(0)[-1:]]); top = full(c); und = top if under is None else full(under); e = top.mean(1, keepdims=True)
    skin(m, V, woven, CLOTH, 60, np.pad(np.concatenate([top, e, und[:, ::-1], e], 1), ((1, 1), (0, 0), (0, 0)), 'edge'))

def coat(m, rng, c, L=.95, look=None):
    """On a peg at the origin, its back to the wall at z = -.10. look: scarf, patched, belt."""
    with m.at(pitch=90): turned(m, [(0, -.11), (.016, -.11), (.012, -.05), (.018, -.01), (.014, .006), (0, .01)], WOODL, 12, solid=False)
    a = rng.uniform(0, 6); q = rng.random(11); shade = lambda i, lo, hi: np.asarray(rgb(c)) * (lo + (hi - lo) * q[i]); dark, base = shade(0, .62, .70), shade(1, .86, 1.10); g = np.random.default_rng(int(a * 1e6)); look = look or g.choice(['scarf', 'patched', 'belt'])
    # Nobody is in it. All its weight hangs from a loop at the back of the neck, so the neck is drawn up to a peak, the shoulders drop, and the front falls open. Rings of it: half its width; how low it is at the side, the back and the front; how deep behind and before; how far each front edge is from the middle
    Y = lambda k: (-.212 - (L - .212) * k,) * 3; G = [(.046, -.088, -.050, -.140, .024, .052, .021), (.086, -.150, -.088, -.180, .034, .064, .030), (.146, -.212, -.138, -.228, .042, .076, .030), (.151, *Y(.17), .044, .082, .014), (.157, *Y(.45), .046, .084, .009), (.171, *Y(.73), .048, .089, .020), (.194, *Y(1), .050, .098, .046)]; U = np.linspace(-1, 1, 121); R = []
    for w, ys, yb, yf, db, df, xe in G:
        th = U * (math.pi - math.asin(xe / w)); s, k = np.sin(th), np.cos(th); R.append(np.stack([w * np.sign(s) * np.abs(s) ** (.80 + .20 * np.abs(U) ** 12), ys * s * s + np.where(k > 0, yb, yf) * k * k, -.044 - np.where(k > 0, db, df) * k], 1))
    T = curve(np.array(R).reshape(len(G), -1), 8).reshape(-1, len(U), 3); v = np.linspace(0, 6, len(T))[:, None]; th = U[None] * 3.0; hush = 1 - .75 * np.abs(U[None]) ** 14
    f = np.clip((v - 1.6) / 4, 0, 1) * hush * (.030 * np.sin(th * 5 + a + v * .25) + .014 * np.sin(th * 9 - a * 2 - v * .3)) + .0062 * np.exp(-((v - 1.8) / 1.1) ** 2) * hush * np.sin(th * 5 + np.sign(th) * v * 2.6 + a) + .0035 * np.exp(-((v - 3.2) / 1.0) ** 2) * np.sin(v * 9 + np.abs(np.sin(th)) * 6 + a)
    T = T + np.stack([np.sin(th) * f * .8 + np.abs(U[None]) ** 6 * np.clip(v - 2, 0, 1) * .010 * np.sin(v * 1.5 + a + (U[None] > 0)), -.010 * np.sin(th * 5 + a) * np.clip(v - 5, 0, 1), -np.cos(th) * f], -1); T[..., 2] = -.092 + .006 * np.logaddexp(0, (T[..., 2] + .092) / .006)          # the wall is behind it
    def at(u, v): i, j = np.clip(np.asarray(v) * 8, 0, len(T) - 1.001), np.clip((np.asarray(u) + 1) * 60, 0, 119.999); I, J = i.astype(int), j.astype(int); i, j = (i - I)[..., None], (j - J)[..., None]; return (T[I, J] * (1 - j) + T[I, J + 1] * j) * (1 - i) + (T[I + 1, J] * (1 - j) + T[I + 1, J + 1] * j) * i
    def on(u, v, out=0.): e = .02; return at(u, v) + norm(np.cross(at(np.asarray(u) + e, v) - at(np.asarray(u) - e, v), at(u, np.asarray(v) + e) - at(u, np.asarray(v) - e))) * np.asarray(out)[..., None]
    low = lambda y: np.interp(y, T[::-1, 5, 1], np.linspace(6, 0, len(T)))          # which ring is at the height y, near the front edges
    u = np.r_[-1, -.976, -.972, np.linspace(-.94, .94, 66), .972, .976, 1]; v = np.r_[np.linspace(0, 2, 11), np.linspace(2, 6, 25)[1:]]; tone = np.tile(base, (len(u) - 1, 1)); tone[[1, -2]] = dark; lining = np.asarray(rgb(c)) * .26 + rgb('#4a4038') * .4
    fabric(m, on(u[None], v[:, None]), .0045, tone, lining); j0 = len(m.P) - 1
    e = np.linspace(-1, 1, 41); e = np.sign(e) * np.abs(e) ** .85; k = np.abs(e)[:, None]          # collar: it stands a finger high inside the neck, turns over, and lies down on the shoulders to its two points
    wide = .060 + .006 * k ** 2 + .030 * k ** 5; f = np.linspace(0, 1, 6)[None]; one = np.linalg.norm(at(e[:, None], .4) - at(e[:, None], 0.), axis=-1) / .4; fall = on(e[:, None] * (1 - .115 * f * k ** 4), f * wide / one, .0100 + (.0035 + .0025 * f) * k ** 4 - .0025 * f ** 3)
    nk = at(e, 0. * e); inn = norm(np.array([0, 0, -.030]) - nk * (1, 0, 1)); hs = .020 - .010 * k ** 2; stand = np.stack([nk + inn * i * (1 - .97 * k ** 6) + np.array([0, 1, 0]) * j * (1 - .9 * k ** 6) for i, j in ((.0050, -.022), (.0045, -.004), (.0045, hs * .75), (.0010, hs * 1.05), (-.0060, hs * .85))], 1)
    fabric(m, np.concatenate([stand, fall], 1), .0040, shade(9, .88, .96), shade(8, .60, .68))
    for s in (-1, 1):
        r = np.linspace(0, 1, 13)[:, None]; f = np.array([0, .05, .13, .35, .7, .96, 1])[None]; lv = .14 + 2.36 * r          # a lapel, rolled back from where the front starts to open
        M = on(s * (1 - f * (.150 * (1 - r) ** .62 * (1 - .25 * np.exp(-r * 9)))), lv, np.interp(f, [0, .05, .13, .35, 1], [.0005, .0062, .0088, .0078, .0060]) * np.minimum(1, (1 - r) * 5 + .25) * np.minimum(1, .45 + r * 4)); fabric(m, M if s > 0 else M[:, ::-1], .0036, shade(3 + 2 * (s > 0), .92, 1.03), dark)
        # sleeves with no arm in them: flat, broad side out, a little bent, and creased where the elbow was
        E_ = -.30 - .38 * L; z = lambda k: -.225 + (E_ + .225) * k; P = np.array([(.072, -.140, -.046, .026, .010), (.110, -.176, -.042, .043, .014), (.149, -.226, -.037, .051, .017), (.173, z(.20), -.031, .056, .019), (.185, z(.45), -.026, .056, .021), (.191, z(.62), -.016, .055, .025), (.198, z(.82), .000, .052, .023), (.203, z(1), .012, .053, .025)])
        P = curve(P, 12)[np.r_[0:40:5, 40:44:2, 44:68, 68:76:2, 76:84:4]]; n = len(P); V = []; ph = np.linspace(0, TAU, 23); ctr = P[:, :3] * (s, 1, 1); D_ = norm(np.gradient(ctr, axis=0))
        for i in range(n + 6):
            j = min(i, n - 1); w = D_[j]; ax = np.array([-s * .46, 0, .89]); ax = norm(ax - w * (ax @ w)); bx = np.cross(w, ax); ra, rb = P[j, 3:]; t = P[j, 1]; o_ = ctr[j]
            end = i - n + 1
            if end > 0: o_ = ctr[-1] + w * (.0006, .066, .069, .0685, .060, -.010)[end - 1]; d = (.0050, .0055, .0040, .0005, -.0015, -.0040)[end - 1]
            else: d = 0.
            b = math.exp(-((t - z(.60)) / .075) ** 2) * (end <= 0); x_ = np.cos(ph); y_ = np.sin(ph); h = d + b * .0056 * (.7 + .3 * math.sin(t * 61 + a)) * np.sin((t - z(.6)) * 160 + 1.6 * y_ + a) * (.35 + .65 * np.clip(x_, 0, 1)) + (.0045 * np.sin(ph * 2 + t * 13 + a + s) + .0024 * np.sin(ph * 3 - t * 31 + a * 2)) * np.clip((-.17 - t) / .1, 0, 1) - .011 * np.exp(-((ph - 1.9 - .5 * math.sin(t * 7 + a)) / .42) ** 2) * np.clip((-.15 - t) / .08, 0, 1) * np.clip((t - E_) / .12, 0, 1) * (end <= 0)
            V.append(o_ + np.outer((ra + h) * x_, ax) + np.outer((rb + h) * np.sign(y_) * np.abs(y_) ** .85, bx))
        V.append(np.repeat(V[-1].mean(0)[None], 23, 0)); V = np.array(V); tone = np.ones((len(V) - 1, 1, 1)) * base; tone[n - 1:n + 3] = shade(4 + 2 * (s > 0), .80, .88); tone[-3:] = lining; tone[-1] = lining * .3
        skin(m, V, woven, CLOTH, 72, tone)
    m.tube(curve([(-.017, -.068, -.0640), (-.014, -.040, -.0560), (-.0105, -.002, -.0460), (0, .0155, -.0440), (.0105, -.002, -.0460), (.014, -.040, -.0560), (.017, -.068, -.0640)], 4), .0030, dark, CLOTH, 6, solid=False)          # the loop
    for s in (-1, 1):                                         # pocket flaps
        yp = -.555 * L / .95; f = np.linspace(0, 1, 5)[None]; e = np.linspace(0, 1, 9)[:, None]; M = on(s * (.895 - .205 * e + .012 * (e - .5) * 2 * f ** 6), low(yp - .010 * e - .050 * f + .006 * f ** 4 * np.abs(e * 2 - 1) ** 6), .0036 + .0050 * np.sin(f * 2.2)); fabric(m, M[::-1] if s > 0 else M, .0034, shade(2 + 2 * (s > 0), .84, .92), dark)
        M = on(s * (.900 - .215 * e), low(yp + .0035 - .010 * e - .005 * f[:, ::4]), .0042); fabric(m, M[::-1] if s > 0 else M, .0030, dark)
    for i in range(4):
        y = -.455 * (L / .95) ** .5 - i * .108 * L / .95; o_ = on(-.950, low(y), .0024); n_ = norm(on(-.950, low(y), .01) - o_)
        with m.at(o_, yaw=math.degrees(math.atan2(n_[0], n_[2])), pitch=90): m.lathe([(.0060, 0), (.0100, .0008), (.0112, .0022), (.0106, .0036), (.0086, .0042), (.0072, .0032), (0, .0030)], BRASS if c != MUST else INK, METAL, 14, solid=False)
        e = np.linspace(.938, .974, 3)[:, None]; fabric(m, on(e, low(y + np.array([[.0022, -.0022]])), .0032)[::-1], .0016, dark)          # and its hole
    def ribbon(ctr, W, w, ripple=0., n=8):                     # a strip along ctr, w across in the direction W, its folds running lengthways
        W = norm(W); x = np.linspace(-.5, .5, n); N_ = norm(np.cross(np.gradient(ctr, axis=0), W)); return ctr[:, None] + W[:, None] * (np.reshape(w, (-1, 1)) * x)[..., None] + N_[:, None] * (np.reshape(ripple, (-1, 1)) * np.cos(x * TAU * 1.5 + .6 + np.linspace(0, 2.4, len(ctr))[:, None]))[..., None]
    if look == 'scarf':                                      # somebody's scarf left round the neck of it, one end thrown over the other
        k1, k2 = [(str(k[0]), str(k[1])) for k in (('#a8433a', '#d9c79a'), ('#3f688c', '#cdbf9c'), ('#5f7f4c', '#d9a441'))][int(g.integers(3))]
        Q = (np.concatenate(m.P[j0:]).reshape(-1, 3) - m.stack[-1][1]) @ m.stack[-1][0]; Q = Q[Q[:, 1] < 0]; rest = lambda x, y, r=.028: Q[np.hypot(Q[:, 0] - x, Q[:, 1] - y) < r, 2].max(initial=0.)          # how far out the coat comes there
        K = [(on(q_, .46, .0185 + .006 * abs(q_)), norm(on(q_, .75) - on(q_, .15)), .058, 0.) for q_ in (-.84, -.62, -.36, 0., .36, .62, .84)]
        tail = lambda s, pts: [((x, y, rest(x, y) + z), (s * wx, -abs(1 - wx * wx) ** .5, 0), w, t_) for x, y, z, wx, w, t_ in pts]
        A = tail(-1, [(.034, -.545, .011, 1, .050, math.pi), (.044, -.480, .012, 1, .066, math.pi), (.046, -.410, .015, 1, .064, math.pi), (.042, -.345, .020, 1, .050, 1.7), (.036, -.290, .024, .97, .054, .2), (.018, -.238, .029, .85, .050, 0), (-.012, -.200, .030, .72, .050, 0)]); B = tail(1, [(.012, -.200, .013, .72, .050, 0), (-.018, -.242, .012, .88, .052, 0), (-.040, -.300, .013, 1, .066, 0), (-.050, -.360, .013, 1, .076, .2), (-.048, -.425, .012, 1, .052, 0)]); K = A + K + B
        K = np.array([[*p_, *w_, w, t_] for p_, w_, w, t_ in K]); K = curve(K, 8); far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(K[:, :3], axis=0), axis=1))]; k = round(far[-1] / .0185); K = np.stack([np.interp(np.linspace(0, far[-1], k + 1), far, x) for x in K.T], 1); W = norm(K[:, 3:6]); N_ = norm(np.cross(np.gradient(K[:, :3], axis=0), W)); W = W * np.cos(K[:, 7:]) + N_ * np.sin(K[:, 7:])
        M = ribbon(K[:, :3], W, K[:, 6], .0050 * np.clip(np.minimum(np.arange(k + 1), k - np.arange(k + 1)) / 5, .35, 1)); col = np.where((np.arange(k) // 2 % 2 == 0)[:, None, None], rgb(k1), rgb(k2)); fabric(m, M, .0058, col)
        for E_, d in ((M[0], M[0] - M[1]), (M[-1], M[-1] - M[-2])):
            for i in range(9): x = i / 8 * 7; p_ = E_[int(min(x, 6))] + (E_[int(min(x, 6)) + 1] - E_[int(min(x, 6))]) * (x - int(min(x, 6))); r = g.normal(0, .0025, 2); m.tube([p_ + (0, .004, 0), p_ + (r[0] * .4, -.014, .001), p_ + (r[0], -.036 + r[1], .0005)], [.0026, .0021, .0024], k2, CLOTH, 5, solid=False)
    elif look == 'belt':                                     # undone: it runs through its loops behind, and its ends hang
        cc = shade(3, .74, .80) * (1 - .03 * rng.random()); yb = -.470 * L / .95; M = on(np.linspace(-.76, .76, 40)[:, None], low(yb + np.array([[.019, .012, -.012, -.019]])), .0062); fabric(m, M[::-1], .0036, cc)
        for s, l in ((-1, .20), (1, .27)):
            q_ = [on(s * u_, low(yb - d), o_) for u_, d, o_ in ((.755, 0, .0062), (.785, .004, .011), (.800, .035, .0185), (.800, .10, .0165), (.795, l, .0125), (.795, l + .055, .0115))]; W = [norm(on(s * (u_ - .05), low(yb - d)) - on(s * (u_ + .05), low(yb - d))) * k + np.array([0, 1., 0]) * (1 - k) for u_, d, k in ((.75, 0, 0), (.78, 0, 0), (.80, .035, .6), (.80, .10, 1), (.795, l, 1), (.795, l + .05, 1))]; X = curve(np.concatenate([q_, W], 1), 4); M = ribbon(X[:, :3], X[:, 3:], .038, .0008, 4); fabric(m, M, .0036, cc)
            v_ = low(yb + np.array([[.025, .010, -.010, -.025]])); fabric(m, on(s * np.array([[.700], [.716]]), v_, np.array([[.0025, .0105, .0105, .0025]]))[::s], .0026, cc * .86)          # a loop
            if s < 0:
                p_ = M[-1].mean(0) + (0, -.010, .001); w = M[-1][-1] - M[-1][0]; w = w * np.sign(w[0])
                with m.at(p_, yaw=math.degrees(math.atan2(-w[2], w[0]))): m.tube(rrect(.052, .032, .006, 0, 2), .0027, BRASS, METAL, 6, solid=False); m.tube([(0, .015, .002), (.002, -.015, .0045)], .0018, BRASS, METAL, 5, solid=False)
    else:
        x0 = -.88 if g.random() < .5 else .72; v_ = -.70 * L / .95; X = np.linspace(0, 1, 6); M = on(x0 + .16 * X[:, None], low(v_ - .075 * X[None] + .006 * X[:, None]), .0036); fabric(m, M[::-1], .0030, mix(c, '#6d5a3c', .7))
        for i in range(8):
            for u0, y0, du, dy in ((x0 + .16 * (i + .5) / 8, v_ + .001, .002, -.008), (x0 + .16 * (i + .5) / 8, v_ - .070, -.002, -.008), (x0 - .004, v_ - .075 * (i + .5) / 8, .017, .001), (x0 + .147, v_ - .075 * (i + .5) / 8, .017, -.001)): m.tube([on(u0, low(y0), .0030), on(u0 + du / 2, low(y0 + dy / 2), .0070), on(u0 + du, low(y0 + dy), .0030)], .0012, '#d9cba6', CLOTH, 4, solid=False)

def life_ring(m, rng, r=.33, t=.068):
    """In the xy plane: cork in painted canvas, four bands lapped over the grab line, which hangs as slack as it was left. Its front is +z."""
    b_ = .205; tw = np.linspace(0, TAU, 21); TOP = t + .0036; o = dict(solid=False); lump = lambda w, k=1.0: .0125 * k * np.exp(-(np.abs((w + math.pi) % TAU - math.pi) / .26) ** 2.4)
    def round_(a, w, R): a, w, R = np.broadcast_arrays(a, w, R); return np.stack([(r + R * np.cos(w)) * np.cos(a), (r + R * np.cos(w)) * np.sin(a), R * np.sin(w)], -1)          # a along the ring, w round it, 0 outside
    seam = lambda w: .0022 * np.exp(-((np.abs(w - math.pi) - .055) / .05) ** 2); grime = lambda V: (.90 + .16 * fbm(V * 9, 3))[..., None]
    for k in range(4):
        b = k * math.pi / 2 + math.pi / 4; e = math.pi / 2 - 2 * b_ + .03
        m.grid(lambda u, v: round_(b + b_ - .015 + u * e, TAU * v, t + seam(TAU * v)), 13, 20, lambda V: rgb('#ddd4be') * grime(V) * (1 - .30 * np.exp(-((np.hypot(V[..., 0], V[..., 1]) - r + t) / .004) ** 2))[..., None], CLOTH, **o); m.N[-1] *= np.sign((m.N[-1] * (m.P[-1] - m.point((0, 0, 0)))).sum(-1).mean())
        ua = np.array([-1, -1, -.985, -.955, -.6, -.2, .2, .6, .955, .985, 1, 1]) * b_; ub = np.array([-.004, .0016, .0030, .0036, .0036, .0036, .0036, .0036, .0036, .0030, .0016, -.004]) + t
        m.grid(lambda u, v: round_(b + np.interp(u, np.linspace(0, 1, 12), ua), TAU * v, np.interp(u, np.linspace(0, 1, 12), ub) + lump(TAU * v)), 11, 28, lambda V: rgb('#a8433a') * (.82 + .30 * fbm(V * 11 + 5, 3))[..., None], CLOTH, **o)
        for s in (-1, 1):                                    # marline, twice round, over the band and the line together
            w = np.linspace(0, TAU * 2, 45); m.tube(round_(b + s * (b_ - .030 + w / TAU * .0135), w, TOP + .0010 + lump(w)), .0030, '#6b5636', LAID, 4, **o)
        q = np.linspace(0, 1, 13); g = b + b_ - .012 + q * (math.pi / 2 - 2 * b_ + .024); mid = b + math.pi / 4; up, side = Sn(mid), C(mid)
        # up on top it has flopped back along the ring; at the sides it hangs low; underneath it drops clear
        out = (.0040 + np.sin(q * math.pi) ** .7 * (.0060 if up > .5 else .0290)) if abs(up) > .5 else .0040 + .0360 * np.sin((q ** .62 if side < 0 else 1 - (1 - q) ** .62) * math.pi) ** 1.1
        z = .010 * np.sin(q * math.pi) * (1 if up > .5 else 0); m.tube(np.stack([(r + t + .0060 + out) * np.cos(g), (r + t + .0060 + out) * np.sin(g), z], 1), .0078, ROPE, LAID, 7, **o)
    j = len(m.P)
    with m.at(scale=.05): lettered(m, 'OLD TOM', 0, -.42, .92, lambda V: mix('#3d4a55', '#ddd4be', .45 * np.clip(noise(V * 3) * 2.4 - .9, 0, 1)[..., None]), 0, .20)          # drawn large, so that its strokes are cut fine enough to bend
    for i in range(j, len(m.P)): V = local(m, i); a, y = math.pi / 2 - V[..., 0] / r, V[..., 1]; R, t0 = m.stack[-1]; w = np.arccos(np.clip(y / t, -1, 1)); m.P[i] = round_(a, w, t + .0018) @ R.T + t0; m.N[i] = norm(np.stack([np.cos(w) * np.cos(a), np.cos(w) * np.sin(a), np.sin(w)], -1) @ R.T)
def oar(m, rng, L=2.55, c=CHALK):
    """Blade up, grip on the floor."""
    m.lathe([(0, 0), (.017, 0), (.020, .03), (.017, .13), (.024, .15), (.027, .60), (.024, 1.4), (.020, L - .62)], tint(WOODL, rng), WOOD, 10, solid=False); m.lathe([(.029, .72), (.032, .73), (.032, .93), (.029, .94)], '#5d4030', CLOTH, 12, solid=False)
    def blade(u, v): a = u * TAU; w = np.interp(v, [0, .3, .75, .97, 1], [.020, .058, .076, .072, .055]); t = np.interp(v, [0, .25, 1], [.020, .011, .005]); return np.stack([w * np.cos(a), L - .63 + v * .63, t * np.sin(a)], -1)
    m.grid(blade, 16, 10, tint(c, rng), WOOD, solid=False); face_out(m); m.quad((-.055, L, -.005), (.055, L, -.005), (.055, L, .005), (-.055, L, .005), c, WOOD, (0, 1, 0), solid=False)

def hanging_lamp(m, drop_, color=GREEN):
    """An oil lamp for the middle of a room: a brass font in a wire harp, a tall chimney, an enamelled shade on three arms, and a smoke bell to keep the soot off the ceiling. The flame is at the origin, the hook at drop_."""
    o = dict(solid=False); c = np.asarray(rgb(color) if isinstance(color, str) else color); G = curve([(.018, -.2045, 0), (.044, -.1945, 0), (.068, -.1740, 0), (.0815, -.1450, 0), (.0800, -.1180, 0), (.0640, -.0960, 0), (.0420, -.0845, 0), (.0290, -.0790, 0)], 2)[:, :2]
    turned(m, [(0, -.2060), (.012, -.2060), *G, (.0265, -.0765), (.0265, -.0690), (.0330, -.0675), (.0340, -.0650), (.0340, -.0480), (.0325, -.0455), (.0270, -.0440)], BRASS, 26, METAL, **o)
    m.lathe([(.0816, -.1385), (.0842, -.1365), (.0842, -.1320), (.0812, -.1300)], BRASS, METAL, 32, **o)          # the band the harp is brazed to
    for k in range(14):                                      # the gallery: a crown of little leaves that grips the glass
        a = k * TAU / 14; e = np.array([C(a), 0, Sn(a)]); s = np.array([-Sn(a), 0, C(a)]); A, B = e * .0335 + (0, -.0470, 0), e * .0375 + (0, -.0290, 0); q = np.array([A - s * .0050, A + s * .0050, B + s * .0032, e * .0383 + (0, -.0250, 0), B - s * .0032])
        for t, n_ in ((((0, 2, 1), (0, 4, 2), (4, 3, 2)), 1), (((0, 1, 2), (0, 2, 4), (4, 2, 3)), -1)): m.tris([q[list(h)] for h in t], np.tile(e * n_, (3, 3, 1)), BRASS, METAL, **o)
    m.tube([(.030, -.0560, 0), (.0540, -.0560, 0)], .0024, BRASS, METAL, 7, **o)
    with m.at((.0540, -.0560, 0), roll=-90): turned(m, [(.0030, -.001), (.0095, 0), (.0110, .0012), (.0110, .0036), (.0095, .0048), (0, .0052)], BRASS, 14, METAL, **o)          # what turns the wick
    m.lathe([(.0125, -.0450), (.0135, -.0320), (.0090, -.0240)], BRASS, METAL, 14, **o); m.lathe([(0, -.030), (.0070, -.0285), (.0105, -.0220), (.0118, -.0100), (.0098, .0040), (.0058, .0180), (.0022, .0290), (0, .034)], '#ffdc9a', GLOW, 16, crease=80, **o)
    P = curve([(.0290, -.0400, 0), (.0325, -.0240, 0), (.0375, -.0040, 0), (.0345, .0200, 0), (.0260, .0480, 0), (.0222, .0800, 0), (.0212, .1300, 0), (.0208, .2050, 0), (.0222, .2150, 0)], 2)[:, :2]; m.lathe(P, '#cfd6cf', GLASS, 20, crease=80, **o)
    i = len(m.P) - 1; y = local(m, i)[..., 1:2]; m.C[i] = m.C[i] * (1 - .55 * np.clip((y - .13) / .085, 0, 1) ** 2)          # smoked towards the top
    # the shade: one sheet, spun, its edge rolled over a wire
    S = curve([(.0400, .1175, 0), (.0560, .1145, 0), (.0860, .1010, 0), (.1230, .0780, 0), (.1580, .0480, 0), (.1830, .0180, 0), (.1910, .0030, 0)], 2)[:, :2]; m.lathe(S, c, METAL, 36, crease=80, **o)
    m.lathe(S[::-1] - (.0008, .0016), '#efe7d6', METAL, 28, flip=False, crease=80, **o); inward(m)
    m.lathe([(.1902, .0040), (.1938, .0035), (.1958, .0008), (.1950, -.0026), (.1925, -.0040), (.1898, -.0028), (.1890, .0010)], c * .42, METAL, 36, crease=80, **o); m.lathe([(.0392, .1155), (.0388, .1195), (.0410, .1212), (.0432, .1195), (.0436, .1168)], BRASS, METAL, 26, **o)
    for a in (.5, 2.594, 4.689): e = np.array([C(a), 0, Sn(a)]); strap(m, [e * .0335 + (0, -.0560, 0), e * .0480 + (0, -.0540, 0), e * .0640 + (0, -.0300, 0), e * .0620 + (0, .0400, 0), e * .0480 + (0, .0920, 0), e * .0412 + (0, .1150, 0)], .0075, (-e[2], 0, e[0]), BRASS, .0016, METAL, 3)
    # the harp: one wire each side, out from the band, round the shade and up to a ring
    for s in (-1, 1):
        q = np.linspace(0, math.pi / 2, 13); up = np.stack([.2085 * np.cos(q) ** .86, .100 + .190 * np.sin(q) ** 1.05], 1); r_ = np.linspace(-math.pi / 2, 0, 6); H = np.concatenate([[(.0835, -.1342), (.1200, -.1342)], np.stack([.1685 + .040 * np.cos(r_), -.0942 + .040 * np.sin(r_)], 1), up[:-1], [(.0090, .2930), (.0045, .3000)]]); m.tube(np.column_stack([s * H[:, 0], H[:, 1], H[:, 0] * 0]), .0034, IRONB, METAL, 6, **o)
        m.ball(.0062, BRASS, METAL, (s * .0850, -.1342, 0), 1, 10, 6, **o)
    m.lathe([(0, .2850), (.0070, .2860), (.0092, .2900), (.0092, .3010), (.0062, .3040), (0, .3045)], BRASS, METAL, 14, **o)
    a = np.linspace(0, TAU, 13); m.tube(np.stack([.0090 * np.cos(a), .3100 + .0090 * np.sin(a), a * 0], 1), .0022, IRONB, METAL, 6, **o); m.tube([(0, .2860, 0), (0, .2700, 0)], .0022, IRONB, METAL, 6, **o)          # the bell hangs from the same boss
    B = curve([(.0040, .2715, 0), (.0110, .2705, 0), (.0200, .2660, 0), (.0290, .2580, 0), (.0400, .2470, 0), (.0560, .2360, 0), (.0620, .2325, 0)], 2)[:, :2]; m.lathe(np.concatenate([[(0, .2745), (.0045, .2735)], B, [(.0628, .2310), (.0612, .2302)]]), '#8f9994', METAL, 26, crease=60, **o); m.lathe(np.concatenate([[(.0612, .2302)], B[::-1] - (.0006, .0014), [(0, .2690)]]), '#2a2622', METAL, 18, flip=False, crease=80, **o); inward(m)
    n = max(1, round((drop_ - .3155) / .034)); h = (drop_ - .3155) / n
    for i in range(n):                                       # a light chain
        a = np.linspace(0, TAU, 9); k = 1 - i % 2; x = .0078 * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .8; m.tube(np.stack([x * (1 - k), .3155 + (i + .5) * h + (h / 2 + .0030) * np.sin(a), x * k], 1), .0020, IRONB, METAL, 4, **o)
def pendant(m, drop_, color=GREEN):
    """An enamelled shade on its flex, bulb at the origin, ceiling at drop_."""
    m.tube([(0, .20, 0), (0, drop_, 0)], .005, INK, CLOTH, 6, solid=False); m.lathe([(.006, drop_ - .036), (.030, drop_ - .034), (.045, drop_ - .028), (.05, drop_ - .012), (.05, drop_)], CREAM, PLAIN, 14, solid=False)
    m.lathe([(.0058, .2235), (.013, .2225), (.022, .218), (.026, .21), (.026, .14), (.045, .125), (.050, .105)], BRASS, METAL, 14, solid=False)
    m.lathe([(.048, .115), (.075, .105), (.135, .070), (.185, .022), (.192, .004), (.196, .0), (.196, -.006)], color, METAL, 24, solid=False); m.lathe([(.194, -.006), (.190, .002), (.130, .062), (.072, .097), (.045, .105)], '#efe7d6', METAL, 24, solid=False, flip=True); inward(m)
    m.lathe([(0, -.048), (.018, -.045), (.034, -.030), (.040, -.006), (.036, .016), (.022, .042), (.017, .058), (.017, .128)], '#ffdc9a', GLOW, 14, solid=False)

def inward(m, i=-1):
    R, t = m.stack[-1]; q = (m.P[i] - t) @ R; q[..., 1] = 0; n = m.N[i] @ R; s = (n * q).sum(-1).mean()
    if s > 0: m.N[i] = -m.N[i]

def rug(m, rng, W=2.5, D=1.7):
    """Woven in bands, a little rucked, with a fringe at each end."""
    cols = [rgb(c) for c in ('#9c4637', '#dccba0', '#3a5f73', '#dccba0', '#9c4637', '#b98a3a')]
    nu, nv = 60, 40; H = lambda x, z: .012 + .014 * np.maximum(0, np.sin(x * 2.1 + z * .8 + 1)) ** 6 * np.clip((W / 2 - np.abs(x)) * 5, 0, 1)
    def f(u, v): x, z = (u - .5) * W, (.5 - v) * D; return np.stack([x + .012 * np.sin(z * 5), H(x, z), z + .01 * np.sin(x * 4)], -1)
    def col(V):
        i, j = np.meshgrid(np.arange(nu + 1) + .5, np.arange(nv + 1) + .5, indexing='ij'); e = np.minimum(np.minimum(i, nu - i) * W / nu, np.minimum(j, nv - j) * D / nv)
        k = np.digitize(e, [.05, .11, .24, .30, .42]); c = np.stack(cols)[k]
        dx, dz = np.abs(i - nu / 2) * W / nu, np.abs(j - nv / 2) * D / nv; dia = np.abs((dx * 2.6) % 1.0 - .5) + dz * 1.5
        c = np.where(((k == 5) & (dia < .42) & (dx < .80))[..., None], cols[2], c); c = np.where(((k == 5) & (dia < .22) & (dx < .80))[..., None], cols[1], c); c = np.where(((k == 2) & ((i // 1 + j // 1) % 4 < 2))[..., None], cols[0], c)
        return c * (.92 + .16 * noise(np.stack([V[..., 0] * 9, V[..., 2] * 40, V[..., 0] * 0], -1))[..., None])
    m.grid(f, nu, nv, col, CLOTH, solid=False, flat=True)
    for s in (-1, 1):
        for i in range(56): z = -D / 2 + (i + .5) * D / 56; m.tube([(s * W / 2, .010, z), (s * (W / 2 + .03), .008, z), (s * (W / 2 + .07), .004, z + rng.normal(0, .010))], .004, '#dccba0', CLOTH, 3, solid=False)

def frame(m, w, h, color=WOODC, t=.055, d=.035, style='plain'):
    """A mitred frame round w x h, against z = 0: plain, gilt, black (a gold slip inside), painted, or lapped (four laths that cross)."""
    x, y = w / 2 + t * .99, h / 2 + t * .99; m.quad((x, -y, .0008), (-x, -y, .0008), (-x, y, .0008), (x, y, .0008), '#8a6f4c', PLAIN, (0, 0, -1), solid=False)          # its back board
    if style == 'lapped':
        r = np.random.default_rng(int(w * 997 + h * 131))
        for s in (-1, 1): plank(m, (w + 4.4 * t, t * 1.15, d * .62), color, (0, s * (h / 2 + t * .45), d * .31), r, .003, .4, solid=False); plank(m, (t * 1.15, h + 4.4 * t, d * .62), color, (s * (w / 2 + t * .45), 0, d * .52), r, .003, .4, solid=False)
        for sx in (-1, 1): [nail(m, (sx * (w / 2 + t * .45), sy * (h / 2 + t * .45), d * .83), 2, 1, .0045, IRONB) for sy in (-1, 1)]
        return
    gold = '#c2913a'; prof = dict(plain=[(0, .30, 0), (0, .82, color), (.14, 1, color), (.86, 1, color), (1, .86, color), (1, 0, color)], painted=[(0, .3, 0), (0, .55, color), (.30, .62, color), (.34, 1, color), (.90, 1, color), (1, .86, color), (1, 0, color)],
        gilt=[(0, .30, 0), (.03, .42, gold), (.12, .42, gold), (.18, .54, gold), (.40, .60, '#8d6226'), (.62, .94, gold), (.74, 1, gold), (.84, .90, gold), (.90, .72, '#8d6226'), (1, .66, gold), (1, 0, '#6b4a22')], black=[(0, .28, 0), (0, .46, gold), (.18, .52, gold), (.20, .44, gold), (.42, .60, color), (.62, 1, color), (.90, 1, color), (1, .84, color), (1, 0, color)])[style]
    for k, (a, b) in enumerate(((w, h), (h, w), (w, h), (h, w))):
        with m.at(roll=90 * k):
            for (o0, z0, _), (o1, z1, c) in zip(prof, prof[1:]):
                q = [(sx * (a / 2 + o * t), -(b / 2 + o * t), z * d) for sx, o, z in ((-1, o0, z0), (1, o0, z0), (1, o1, z1), (-1, o1, z1))]
                g = c == gold or c in ('#8d6226', '#6b4a22'); m.quad(*q[::-1], c, METAL if g else WOOD, norm(np.array([0, (z1 - z0) * d, (o1 - o0) * t]) + 1e-9), solid=False)
    if style == 'gilt':
        for sx in (-1, 1):
            for sy in (-1, 1):                                # leaves in the corners
                o = np.array([sx * (w / 2 + t * .72), sy * (h / 2 + t * .72)])
                for a, L in ((0, 1.35), (90, 1.35), (45, .85)):
                    q = math.radians(a); u = -np.array([sx * C(q), sy * Sn(q)]); v = np.array([-u[1], u[0]]); wide = t * (.30 if a != 45 else .24)
                    def leaf(i, j, o=o, u=u, v=v, L=L * t, wide=wide): x = j * 2 - 1; e = wide * np.sin(np.clip(i * .93 + .07, 0, 1) * math.pi) ** .7 * (1 + .22 * np.cos(i * 6 * math.pi)); return np.concatenate([o + u * (i * L)[..., None] + v * (x * e)[..., None], (d * (.97 + .05 * np.exp(-(x / .16) ** 2) + .16 * (1 - x ** 2) * np.sin(np.clip(i, 0, 1) * math.pi) ** .6))[..., None]], -1)
                    m.grid(leaf, 12, 6, '#d9a94c', METAL, solid=False); m.N[-1] = m.N[-1] * np.sign((m.N[-1] @ m.stack[-1][0][:, 2])[..., None] + 1e-9)
                with m.at((*o, d * .99), pitch=90): m.lathe([(t * .15, 0), (t * .13, t * .06), (0, t * .10)], '#e2b65c', METAL, 12, solid=False)


GILT = '#d6a03c'


def shop_sign(m, what, color, rng):
    """Hangs out over the street. The wall is at x = 0, the board runs along +x, a face to either side."""
    W, H, x0 = .74, .62, .17; cx = x0 + W / 2; T = .012
    m.box((.016, .52, .055), IRONB, METAL, .004, pos=(.008, .10, 0), solid=False, fine=True)                     # plate, bar, stay, scrolls
    for y in (-.11, .31): nail(m, (.016, y, 0), 0, 1, .012)
    m.tube([(0, .20, 0), (x0 + W + .06, .20, 0)], .0115, IRONB, METAL, 10, solid=False); m.ball(.021, IRONB, METAL, (x0 + W + .075, .20, 0), solid=False)
    rod(m, [(.01, -.10, 0), (.05, .02, 0), (.16, .12, 0), (.32, .165, 0), (.44, .190, 0)], .0085, IRONB, METAL, 8)
    def scroll(x, y, r, t0, t1, d=1):
        t = np.linspace(0, 1, 34); a = np.radians(t0 + (t1 - t0) * t); q = r * (1 - .80 * t); m.tube(np.stack([x + d * q * np.cos(a), y + q * np.sin(a), a * 0], 1), np.interp(t, [0, .9, 1], [.0072, .0066, .010]), IRONB, METAL, 8, solid=False)
    scroll(.115, .075, .062, 60, -560); scroll(.12, .285, .078, -90, 480); scroll(.31, .262, .055, 270, -300)
    for x in (cx - W * .36, cx + W * .36):                    # rings
        a = np.linspace(0, TAU, 17); m.tube(np.stack([a * 0 + x, .186 + .024 * np.cos(a), .024 * np.sin(a)], 1), .0042, IRONB, METAL, 6, solid=False); m.tube(np.stack([x + .017 * np.cos(a), .150 + .020 * np.sin(a), a * 0], 1), .0042, IRONB, METAL, 6, solid=False)
    with m.at((cx, .128, 0), pitch=rng.normal(0, 2)):         # the board: a swept top, a gilt bead round the edge
        n = 28; q = np.linspace(-1, 1, n); top = -.052 + .052 * np.abs(q) ** 3 * 0 + .034 * np.cos(q * math.pi); E = [(x * W / 2, y) for x, y in zip(q, top)]; E = E + [(W / 2, -H + .05), (W / 2 - .05, -H), (-W / 2 + .05, -H), (-W / 2, -H + .05)]
        E = np.array(E); c0 = np.array([0, -H / 2]); L = len(E); nx = np.roll(E, -1, 0); F = lambda P, z: np.concatenate([P, np.full((len(P), 1), z)], 1); mid = np.tile(c0, (L, 1))
        side = norm(np.stack([nx[:, 1] - E[:, 1], E[:, 0] - nx[:, 0]], 1)); side *= np.sign((side * (E - c0)).sum(1, keepdims=True)); col = tint(color, rng, .95, 1.03)
        for s in (-1, 1):
            cut = [-H, -H + .05, -.415, -.4128, -.208, -.2058, -.0862]; wd = lambda y: W / 2 - max(0, -H + .05 - y)          # three boards edge to edge, and the seams between them
            for b0, b1 in zip(cut, cut[1:]):
                gap = b1 - b0 < .003; q_ = [(-wd(b0), b0), (wd(b0), b0), (wd(b1), b1), (-wd(b1), b1)]; T3 = np.array([[(*q_[i], s * T) for i in t] for t in ((0, 1, 2), (0, 2, 3))]); m.tris(T3, np.tile((0., 0., s), (2, 3, 1)), col * (.22 if gap else 1), PLAIN if gap else PAINT, 0.0, False, None if gap else (T3[..., 0], T3[..., 1]))
            t_ = np.stack([q * W / 2, top], 1); lo = np.stack([q * W / 2, 0 * q - .0862], 1); T3 = np.concatenate([np.stack([F(lo[:-1], s * T), F(lo[1:], s * T), F(t_[1:], s * T)], 1), np.stack([F(lo[:-1], s * T), F(t_[1:], s * T), F(t_[:-1], s * T)], 1)]); m.tris(T3, np.tile((0., 0., s), (len(T3), 3, 1)), col, PAINT, 0.0, False, (T3[..., 0], T3[..., 1]))
            R = c0 + (E - c0) * np.array([1 - .10 * .62 / W, 1 - .10]); m.tube(F(np.concatenate([R, R[:1]]), s * (T + .001)), .0075, GILT, METAL, 7, solid=False)
        N3 = np.concatenate([side, side[:, :1] * 0], 1)[:, None].repeat(3, 1); g0 = np.r_[0, np.cumsum(np.linalg.norm(nx - E, axis=1))]; ga, gb, gz = g0[:-1], g0[1:], np.full(L, T); m.tris(np.concatenate([np.stack([F(E, -T), F(nx, -T), F(nx, T)], 1), np.stack([F(E, -T), F(nx, T), F(E, T)], 1)]), np.concatenate([N3, N3]), col * .92, PAINT, 0.0, False, (np.concatenate([np.stack([ga, gb, gb], 1), np.stack([ga, gb, ga], 1)]), np.concatenate([np.stack([-gz, -gz, gz], 1), np.stack([-gz, gz, gz], 1)])))          # it peels there too
        for x in (-W * .36, W * .36):                             # a strap over the top, bolted through, with an eye forged in it
            y = .034 * math.cos(x / (W / 2) * math.pi); a = np.linspace(0, TAU, 17); m.tube(np.stack([a * 0 + x, -.0028 + .0125 * np.cos(a), .0125 * np.sin(a)], 1), .0036, IRONB, METAL, 7, solid=False); m.box((.030, .0045, T * 2 + .0088), IRONB, METAL, .001, pos=(x, y + .0024, 0), solid=False, fine=True)
            for s in (-1, 1): m.box((.030, .118, .0042), IRONB, METAL, .001, pos=(x, y - .0555, s * (T + .0022)), solid=False, fine=True); [nail(m, (x, y - d, s * (T + .0043)), 2, s, .0075, IRONL) for d in (.068, .100)]
        for s in (0, 180):
            with m.at((0, -H / 2 - .005, 0), yaw=s):
                z = T + .004
                if what == 'pretzel':
                    K = curve([(-.112, -.098, .020), (-.080, -.050, .016), (-.020, .030, .022), (.055, .085, .0), (.110, .120, 0), (.158, .080, 0), (.150, -.010, 0), (.085, -.105, 0), (0, -.135, 0), (-.085, -.105, 0), (-.150, -.010, 0), (-.158, .080, 0), (-.110, .120, 0), (-.055, .085, .0), (.020, .030, .002), (.080, -.050, .012), (.112, -.098, .020)], 7); K = np.asarray(K) + (0, .012, z + .008)
                    t = np.linspace(0, 1, len(K)); m.tube(K, .015 + .012 * np.sin(t * math.pi) ** .6, GILT, METAL, 12, solid=False)
                    for i in range(9): j = int(len(K) * (.30 + .05 * i)); m.box((.010, .007, .007), '#f0dca0', METAL, .002, pos=tuple(K[j] + (0, 0, .026)), solid=False)
                    for d in (-1, 1):                         # an ear of wheat either side
                        stem = curve([(d * .045, -.205, z), (d * .16, -.175, z + .002), (d * .245, -.085, z + .002), (d * .275, .06, z)], 6); stem = np.asarray(stem); m.tube(stem, .0038, GILT, METAL, 6, solid=False)
                        for i in range(9):
                            k = len(stem) - 1 - int(i * 1.35); p_ = stem[k]; t_ = norm(stem[min(k + 1, len(stem) - 1)] - stem[k - 1]); w_ = np.array([-t_[1], t_[0], 0])
                            for g in ((-1, 1) if i else (0,)): a_ = p_ + w_ * g * .004; b_ = a_ + t_ * .030 + w_ * g * .013 + (0, 0, .004); m.tube([a_, (a_ + b_) / 2 + (0, 0, .003), b_], [.002, .0072, .001], GILT, METAL, 7, solid=False)
                else:
                    B = [(.052, -.150), (.075, -.150), (.078, -.136), (.040, -.112), (.036, -.092), (.066, -.070), (.098, -.020), (.112, .040), (.128, .046), (.128, .060), (.104, .062)]
                    with m.at((0, -.03, z - .012), scale=(1, 1, .34)): m.lathe(B, GILT, METAL, 40, solid=False); m.lathe([(.104, .055), (0, .050)], '#7a561e', METAL, 40, solid=False, flip=False)
                    m.tube([(-.012, .02, z + .004), (.052, .118, z + .010), (.085, .168, z + .010)], [.012, .0095, .016], GILT, METAL, 10, solid=False); m.ball(.019, GILT, METAL, (.090, .176, z + .010), solid=False)
                    for d in (-1, 1):                         # a sprig either side
                        stem = np.asarray(curve([(d * .13, -.175, z), (d * .205, -.10, z + .002), (d * .235, .01, z + .002), (d * .215, .115, z)], 6)); m.tube(stem, .0036, GILT, METAL, 6, solid=False)
                        for i in range(1, 7):
                            k = int(len(stem) * i / 7); t_ = norm(stem[min(k + 1, len(stem) - 1)] - stem[k - 1]); w_ = np.array([-t_[1], t_[0], 0])
                            for g in (-1, 1): a_ = stem[k]; b_ = a_ + t_ * .030 + w_ * g * .040 + (0, 0, .003); v_ = norm(b_ - a_); q_ = np.array([-v_[1], v_[0], 0]) * .011; c_ = a_ + (b_ - a_) * .5 + (0, 0, .006); m.tris([[a_, c_ - q_, c_], [a_, c_, c_ + q_], [c_ - q_, b_, c_], [c_, b_, c_ + q_]], np.array([[norm(np.array([0, 0, 1.]) + sg * q_ * 40)] * 3 for sg in (-1, 1, -1, 1)]), GILT, METAL, 0.0, False)


def chimney(m, wall, stone, slope, rng):
    """A stack through a roof that falls towards +z by `slope`; y = 0 is the tiles at its middle. Plastered, corbelled out in brick at the top, two pots, and mortar worked round where it meets the tiles."""
    W, D, H = .35, .275, 1.52; y = lambda z: -z * slope
    m.box((W * 2, H + 1.0, D * 2), wall, PLASTER, .02, pos=(0, H / 2 - .5, 0))
    for k, (o, h) in enumerate(((.022, .075), (.050, .075), (.078, .075))):                 # three courses, each further out
        Y = H - .02 + k * .078
        for (lx, lz, ax) in ((W + o, D + o, 0), (D + o, W + o, 1)):
            n = 3 if ax == 0 else 2
            for s in (-1, 1):
                cs = [tint(rng.choice(['#a8634a', '#b06a4c', '#98553f']), rng, .85, 1.1) for i in range(n)]; es = np.linspace(-lx, lx, n + 1) if k != 1 else np.r_[-lx, np.linspace(-lx, lx, n + 1)[:-1] + lx / n, lx]          # the middle course breaks the joints of the others
                for e0, e1, ci in zip(es, es[1:], cs + cs[:1]):
                    L = e1 - e0; q = (e0 + e1) / 2; p = (q, Y + h / 2, s * (lz - .055)) if ax == 0 else (s * (lz - .055), Y + h / 2, q)
                    m.box((L - .008, h, .11) if ax == 0 else (.11, h - .004, L - .008), ci, STONE, .008, pos=p, solid=False)
        m.box((W * 2 + o * 2 - .02, h, D * 2 + o * 2 - .02), '#8d7e6a', STONE, 0, pos=(0, Y + h / 2 + .005, 0), solid=False)
    m.box((W * 2 + .20, .075, D * 2 + .20), stone, STONE, .02, pos=(0, H + .25, 0), solid=False)
    for q in (-.17, .17):
        with m.at((q, H + .285, 0), roll=rng.normal(0, 1.5)):
            m.lathe([(.15, 0), (.135, .035), (.10, .05)], '#8d7e6a', STONE, 18, solid=False); m.lathe([(.104, .0), (.090, .30), (.098, .31), (.118, .325), (.118, .355), (.100, .365), (.080, .365), (.078, .10), (0, .10)], '#a5583d', TILE, 20, solid=False)
    P, N = [], []; C_ = [(-1, 1), (1, 1), (1, -1), (-1, -1)]                                # mortar
    k = 4; mix_ = lambda A, B, t: np.array(A) * (1 - t) + np.array(B) * t; rings = ((.002, .165), (.058, .128), (.104, .080), (.116, -.030))          # out over the tops of the tiles, and down between them
    for (a, b), (c, d) in zip(C_, C_[1:] + C_[:1]):
        out = np.array([a + c, 0, b + d], float) / 2; r_ = rng.uniform(-.012, .012, (k + 1, 4)); r_[[0, -1]] = 0
        for (o0, h0), (o1, h1), q in zip(rings, rings[1:], range(3)):
            n_ = norm(out * (h0 - h1) + np.array([0, o1 - o0, 0])); at = lambda o, h, t, e: mix_((a * (W + o), y(b * (D + o)) + h, b * (D + o)), (c * (W + o), y(d * (D + o)) + h, d * (D + o)), t) + (0, e, 0)
            for i in range(k):
                A, B = at(o0, h0, i / k, r_[i, q]), at(o0, h0, (i + 1) / k, r_[i + 1, q]); E_, F_ = at(o1, h1, i / k, r_[i, q + 1]), at(o1, h1, (i + 1) / k, r_[i + 1, q + 1]); P += [[A, E_, F_], [A, F_, B]]; N += [[n_] * 3] * 2
    m.tris(np.array(P), np.array(N), '#a59a86', STONE, solid=False)


def jetty_post(m, rng, y0, y1, rope=False):
    i0 = len(m.P)
    log(m, (0, y0, 0), (0, y1, 0), .128, .106, rng, bend=.0, solid=None)
    collar(m, y1 - .16, .1135, .05, seg=24)
    if rope:
        a = np.linspace(0, TAU * 3.4, 90); m.tube(np.stack([(.127 - .004 * (a / TAU % 1)) * np.cos(a), y1 - .46 + a / TAU * .031, (.127 - .004 * (a / TAU % 1)) * np.sin(a)], 1), .0155, ROPE, LAID, 9, solid=False)
    m.warp(lambda p: p + np.stack([.02 * np.sin(p[:, 1] * 2), p[:, 1] * 0, .02 * np.cos(p[:, 1] * 2.4)], 1), i0)

def yard_lamp(m, rng, h=2.75, down=1.6):
    """A timber post with an iron bracket; the bulb hangs at (.50, h - .18, 0)."""
    j = len(m.P); pole(m, h + .12, .070, .055, rng, bend=.012, start=-down); mid = plumb(m, j, 0, h - .18); signpost(m, lambda y: np.interp(y, [-down, h + .12], [.072, .058]), h + .126, 2, own(rng), -1.2, at=mid)
    rod(m, [(.05, h, 0), (.20, h + .10, 0), (.42, h + .08, 0), (.50, h - .02, 0)], .013, IRONB); rod(m, [(.055, h - .34, 0), (.16, h - .10, 0), (.24, h + .08, 0)], .010, IRONB); collar(m, h - .02, .062); collar(m, h - .34, .064)
    with m.at((.50, h - .18, 0), scale=.58): hanging_lamp(m, .19 / .58, GREEN)


# ---- what people left ----
SACK = PchipInterpolator([0, .03, .09, .22, .42, .62, .74, .81, .855, .88, .92, 1], np.column_stack([[0, .150, .208, .232, .224, .204, .170, .104, .056, .054, .080, .112], [0, .004, .035, .125, .270, .410, .480, .520, .556, .572, .604, .655]]))          # half its outline: nothing about flour has a corner

def sack(m, rng, c='#a59779', s=1.0, lying=False):
    """Flour sack: settled on its corners, gathered hard at the neck, a blue band woven in."""
    a = rng.uniform(0, 6); c = tint(c, rng, .92, 1.05); lean = rng.normal(0, .018, 2); g = np.random.default_rng(int(a * 1e6)); j0 = len(m.P)
    with m.at((0, .17 * s if lying else 0, 0), roll=90 if lying else 0, scale=s):
        def f(u, v):
            t = u * TAU; r, y = SACK(np.clip(v, 0, 1))[..., 0], SACK(np.clip(v, 0, 1))[..., 1]
            flat = 1 - np.exp(-(((t - TAU / 4 + math.pi) % TAU - math.pi) / .82) ** 4 - ((v - .33) / .17) ** 4)          # full and tight where the mark goes
            up = np.clip((v - .5) / .34, 0, 1) * (v < .87); pl = np.abs(np.sin(t * 6.5 + a + .8 * np.sin(t * 2))) - .5; r = r * (1 + .045 * np.sin(t * 3 + a + v * 5) + .085 * np.cos(t * 2) * (v < .8) * (1 - up) + .055 * np.cos(t * 4) * np.exp(-((v - .09) / .10) ** 2) + .24 * pl * up ** 1.5 + (.20 * np.sin(t * 7 + a) + .08 * np.sin(t * 13)) * (v > .87) * (v - .84) * 6)
            y = y - .016 * flat * np.sin(t * 5 + a * 2) * np.exp(-((v - .30) / .12) ** 2) + .020 * np.sin(t * 7 + a * 3) * (v > .95); r = r - .012 * flat * np.maximum(0, np.sin(v * 26 + 3 * np.sin(t * 2 + a))) ** 3 * (v > .1) * (v < .6)
            tied = np.interp(v, [.855, .88], [.056, .054]); r = r + (tied - r) * .85 * np.exp(-((v - .868) / .022) ** 4)          # the string pulls the folds in to one round neck
            return np.stack([r * np.cos(t) + lean[0] * v * v * 3, y, r * np.sin(t) + lean[1] * v * v * 3], -1)
        band = ((.497, .540), (.451, .470)); Rv = np.sort(np.r_[np.linspace(0, 1, 43), [e + s for q in band for e in q for s in (-.0015, .0015)]]); Rb = np.any([(Rv > p) & (Rv < q) for p, q in band], 0)          # rows of cloth, some of them blue
        def weave(V): y = V[..., 1]; b = np.broadcast_to(Rb * .62, y.shape); k = c * (.86 + .20 * np.clip(y / .3, 0, 1) + .07 * np.sin(np.arctan2(V[..., 2], V[..., 0]) * 9 + a))[..., None]; return k + (rgb('#4d7690') - k) * b[..., None]
        m.grid(lambda u, v: f(1 - u, Rv[np.round(v * (len(Rv) - 1)).astype(int)]), 84, len(Rv) - 1, weave, CLOTH, solid=False)
        q = local(m, -1); k = np.clip(1.5 - np.hypot(q[..., 0], q[..., 2]) / .09, 0, 1)[..., None] * (q[..., 1:2] < .1); R_ = m.stack[-1][0]; m.N[-1] = norm(m.N[-1] * (1 - k) - norm(R_[:, 1]) * k)          # the middle of its bottom is flat
        m.grid(lambda u, v: f(u, .86 + v * .14) * (.985, 1, .985), 84, 6, c * .62, CLOTH, solid=False)
        if g.random() < .75:                                 # the miller's mark, inked through a plate
            j = len(m.P); lettered(m, g.choice(['FLOUR', 'MEAL', 'BRAN']), 0, .185, .062, lambda V: mix(c, '#3b3a3c', .76 - .24 * np.clip(noise(V * 70) * 2 - 1, 0, 1)[..., None]), .0022, .15, 1.15); [stroke(m, [(x * q, y) for x in (-.085, 0, .085)], .0045, .0022, mix(c, '#3b3a3c', .6)) for y, q in ((.262, 1), (.172, 1))]; vs = np.linspace(.03, .74, 60)
            for i in range(j, len(m.P)):
                R_, t_ = m.stack[-1]; k = R_[:, 0] @ R_[:, 0]; q = (m.P[i] - t_) @ R_ / k; sh = q.shape[:-1]; q = q.reshape(-1, 3); u = (.25 - q[:, 0] / .235 / TAU) % 1; G = f(u[:, None] * np.ones(60), vs * np.ones((len(u), 1))); p = np.stack([[np.interp(y, e[:, 1], e[:, x]) for x in (0, 1, 2)] for e, y in zip(G, q[:, 1])]); n_ = norm(p * (1, 0, 1)); m.P[i] = (p + n_ * .0028).reshape(*sh, 3) * k @ R_.T + t_; m.N[i] = n_.reshape(*sh, 3) @ R_.T / math.sqrt(k)
        m.grid(lambda u, v: (lambda E, C_: C_ + (E - C_) * (1 - v[..., None]) * (1.02, 1, 1.02) - (0, .018, 0) * (4 * v * (1 - v))[..., None])(f(u, .872 + 0 * v), np.array([lean[0] * 2.28, .560, lean[1] * 2.28])), 84, 4, c * .30, CLOTH, solid=False); m.N[-1] = m.N[-1] * np.sign(m.N[-1][..., 1:2] + 1e-9)       # gathered shut
        q = np.linspace(0, TAU * 2.6, 44); X = lean[:, None] * .86 ** 2 * 3; m.tube(np.stack([.060 * np.cos(q) + X[0], .560 + .010 * np.sin(q * .38), .060 * np.sin(q) + X[1]], 1), .0065, '#6d5a3c', CLOTH, 6, solid=False)
        for e in (2.5, 3.3) if lying else (.5, 1.1): m.tube(curve([(.060 * C(e) + X[0][0], .565, .060 * Sn(e) + X[1][0]), (.112 * C(e) + X[0][0], .560, .112 * Sn(e) + X[1][0]), (.178 * C(e + .1), .505, .178 * Sn(e + .1)), (.214 * C(e + .15), .43, .214 * Sn(e + .15))], 4), .0055, '#6d5a3c', CLOTH, 5, solid=False); m.ball(.0105, '#6d5a3c', CLOTH, (.216 * C(e + .15), .428, .216 * Sn(e + .15)), seg=7, rings=5, solid=False)
        m.lathe([(0, 0), (.20, .02), (.21, .3), (.12, .55)], c, CLOTH, 8); drop(m)
    if lying:                                                # it settles: flat below, nearly flat on top, wider for it, and the neck hangs
        with m.at(scale=s):
            def lies_(q):
                x, y, z = q.T; r = np.hypot(y - .17, z) + 1e-9; co, si = np.abs(z) / r, np.abs(y - .17) / r; e = np.maximum(co ** 3.2 + si ** 3.2, 1e-6) ** (-1 / 3.2); k = np.clip(r / .19, 0, 1); e = 1.12 + (e - 1.12) * k * k * (3 - 2 * k); up = np.clip((y - .17) / .09, 0, 1); far = np.clip((np.abs(x) - .40) / .22, 0, 1)
                h = .168 + (y - .17) * (e * (.70 - .06 * up)) - .105 * far ** 1.4 + .012 * np.sin(x * 9 + a) * up; return np.stack([x, np.where(h < -.03, -.03 - .032 * np.tanh((-.03 - h) / .032), h), z * e * 1.07], 1)          # the neck lies down on the floor under the pallet, not through it
            m.bent(lies_, j0)
    if wet(m): stood(m, j0, g.uniform(.05, .10), .45)

def loaf(m, rng, L=.26, long=False):
    """A country loaf proved in a basket, so flour in rings; or a long one. Slashed before it went in, and burst along the cuts: a pale swollen crumb and a dark lip."""
    r = own(rng); a, b, h = (.215, .038, .056) if long else (L / 2, L / 2 * r.uniform(.80, .94), L * r.uniform(.40, .46)); ph = r.uniform(0, 40, 3); dark, gold, pale = (np.asarray(rgb(q)) * k for q, k in (('#7d5230', r.uniform(.8, 1.15)), ('#b27c48', r.uniform(.85, 1.1)), ('#cc9c5c', r.uniform(.92, 1.08))))
    fl_ = ((.24, .33), (.45, .54), (.64, .72), (.81, .865)); rho = np.r_[0, sorted([.12, *[q + e for a_, b_ in fl_ for q, e in ((a_, -.012), (a_, .012), (b_, -.010), (b_, .010))], .93, .972, 1.0])]; n, K = 38, len(rho); lump = lambda x, z: 1 + .06 * (noise(np.stack([x * 21, x * 0, z * 21], -1) + ph) - .5)
    Y = lambda x, z: .012 + (h - .012) * np.clip(1 - np.clip(np.hypot(x / a, z / b), 0, 1) ** (3.2 if long else 2.3), 0, 1) ** .56 * lump(x, z)
    def f(u, v):
        i = np.round(v * (K + 1)).astype(int); q = np.r_[rho, .97, .86][np.clip(i, 0, K + 1)]; t = u * TAU; e = 1 + .03 * np.sin(t * 2 + ph[0]) + .02 * np.sin(t * 5 + ph[1]); x, z = a * q * np.cos(t), b * q * np.sin(t)
        y = np.where(i < K, Y(x, z), np.where(i == K, .010, .0)); return np.stack([x * np.where(i > 2, e, 1), y, z * np.where(i > 2, e, 1)], -1)
    def crust(V):
        x, y, z = V[..., 0], V[..., 1], V[..., 2]; q = np.hypot(x / a, z / b); g = np.clip(1.15 - y / h * .55 + 1.5 * (fbm(V * 42 + ph, 2) - .5), 0, 1)[..., None]; c = dark * (1 - g) + gold * g; c = c * np.where(y < .006, .55, 1)[..., None]
        R = np.r_[rho, 1, 1][:V.shape[1]]; ring = np.array([any(a_ < q_ < b_ for a_, b_ in fl_) for q_ in R])[None, :] * np.ones(q.shape) * (not long) + .4 * long; fl = (ring * np.clip(noise(V * 30 + ph) * 3.4 - 1.15, 0, 1) * np.where(q < .5, .50, .62))[..., None]; return c * (1 - fl) + rgb('#dccbab') * fl
    m.grid(f, n, K + 1, crust, CLOTH, solid=False)
    cuts = [(x, 0, 32, .062, .0125) for x in np.linspace(-.150, .150, 6)] if long else [[(x * L, 0, 68, L * .36 * (1 - 1.4 * abs(x)), L * .052) for x in (-.23, 0, .23)], [(0, 0, 12, L * .38, L * .066), (0, 0, 102, L * .32, L * .060)], [(.0, -.01, 8, L * .42, L * .080)]][int(r.integers(3))]
    for cx, cz, ang, l, w in cuts:
        q = math.radians(ang + r.normal(0, 4)); d, s = np.array([C(q), Sn(q)]), np.array([-Sn(q), C(q)]); T = np.linspace(-1, 1, 11); wd = w * (1 - T ** 2) ** .62 * (1 + .22 * (r.random(11) - .5)); bend = .10 * l * (1 - T ** 2); at = lambda o, up: (lambda p: np.column_stack([p[:, 0], Y(p[:, 0], p[:, 1]) + up, p[:, 1]]))(np.array([cx, cz]) + d * (T * l)[:, None] + s * (bend + o * wd)[:, None])
        S = np.stack([at(-1, -.002), at(-.72, .0026 + .12 * wd), at(-.1, .0030 + .28 * wd), at(.5, .0026 + .18 * wd), at(.72, .0026 + .10 * wd)]); S[2, :, 1] += r.normal(0, .0012, 11)          # crumb
        E = np.stack([at(.66, .001 + .10 * wd), at(.80, .002 + .52 * wd), at(.98, .002 + .46 * wd), at(1.25, -.002)])          # the ear, torn up along one side
        for Q, col in ((S, lambda V: pale * (.74 + .5 * noise(V * 120 + ph))[..., None] * np.array([.62, .95, 1.08, .98, .70])[:, None, None]), (E, lambda V: np.ones(V.shape) * np.array([.35, .62, .85, 1.0])[:, None, None] * dark * 1.25)): m.grid(lambda u, v, Q=Q: Q, len(Q) - 1, 10, col, CLOTH, True, solid=False)

def plate(m, rng, r=.115, c=CHALK, rim='#3a5f73', seg=36):
    """Enamelled tin: a foot, a well, a broad lip and a coloured edge."""
    o = dict(solid=False); d = np.asarray(rgb(rim)) * .75
    m.lathe([(0, .004), (r * .55, .004), (r * .57, .001), (r * .60, .001), (r * .63, .005), (r * .72, .0125), (r * .97, .0195)], c, METAL, seg, **o)
    m.lathe([(r * .94, .0205), (r * .73, .0145), (r * .67, .0095), (r * .60, .0070), (0, .0066)], c, METAL, seg, flip=False, **o)
    m.lathe([(r * .965, .0190), (r * .995, .0194), (r * 1.004, .0212), (r * .995, .0230), (r * .935, .0208)], d, METAL, seg, **o); m.lathe([(r * .80, .0168), (r * .785, .0163)], d, METAL, seg, flip=False, **o)

def fork(m, L=.185, c='#9da0a0'):
    """Tinned iron, lying along z on y = 0, its tines towards -z."""
    a = L / 2; strap(m, [(0, .0024, a), (0, .0022, a * .985), (0, .0017, a * .90), (0, .0016, a * .70), (0, .0045, a * .1), (0, .0070, -a * .30), (0, .0052, -a * .38), (0, .0036, -a * .47)], [.009, .0150, .0190, .0150, .0066, .0066, .0150, .0205], (1, 0, 0), c, .0020, METAL, 3)
    for i in range(4): x = (i - 1.5) * .0058; strap(m, [(x * .94, .0038, -a * .455), (x, .0022, -a * .58), (x, .0024, -a * .80), (x, .0040, -a)], [.0044, .0034, .0030, .0014], (1, 0, 0), c, .0018, METAL, 3)
def knife(m, L=.205, c='#9da0a0'):
    """Beside it, its edge to the left."""
    a = L / 2; H = curve([(1.0, .0050, 0), (.985, .0088, 0), (.93, .0106, 0), (.72, .0098, 0), (.42, .0084, 0), (.18, .0080, 0)], 2)[:, :2]; m.tube([(0, .0063, z * a) for z in H[:, 0]], list(H[:, 1]), '#5e3f2c', WOOD, 14, solid=False, flat=.60)
    m.tube([(0, .0060, a * z) for z in (.185, .17, .125, .105)], [.0080, .0088, .0084, .0060], c, METAL, 14, solid=False, flat=.62); strap(m, [(0, .0058, a * .12), (0, .0050, -a * .2), (.0004, .0036, -a * .60), (.0014, .0024, -a * .84), (.0034, .0016, -a * .96), (.0056, .0014, -a)], [.0120, .0158, .0172, .0150, .0090, .0030], (1, 0, 0), c, .0016, METAL, 4)
    for z in (.78, .34): m.lathe([(.0025, -.002), (.0023, .0004), (0, .0008)], BRASS, METAL, 8, solid=False); m.P[-1] = m.P[-1] + m.stack[-1][0] @ np.array([0, .0063 + .6 * np.interp(z, H[::-1, 0], H[::-1, 1]), z * a])

def supper(m, rng, r=.115):
    """What was left on the one plate that got used: a slice with a bite out of it, crumbs, the fork put down."""
    g = own(rng)
    with m.at((0, .0082, 0), pitch=-90): blot(m, -.036, -.014, .015, .0004, '#b98a50', g, 18, 4, .16)
    n = 76; q = np.arange(n + 1) * TAU / n; d = np.stack([np.cos(q), np.sin(q)], 1); lo = curve([(.0330, -.0315, 0), (.0365, -.0280, 0), (.0350, -.0080, 0), (.0395, .0080, 0), (.0385, .0215, 0), (.0260, .0320, 0), (0, .0370, 0)], 4)[:, :2]; lo = np.concatenate([lo, (lo * (-1, 1))[::-1][1:], lo[:1]]); w = np.unwrap(np.arctan2(lo[:, 1], lo[:, 0])); R = np.interp((q - w[0]) % TAU + w[0], w, np.hypot(*lo.T)); whole = R.copy()
    for x, y, b in ((.0370, .0270, .0165), (.0225, .0400, .0140), (.0450, .0090, .0125)): p = d @ np.array([x, y]); k = b * b - (x * x + y * y - p * p); hit = (k > 0) & (p > 0); R = np.where(hit, np.minimum(R, p - np.sqrt(np.maximum(k, 0))), R)          # three teeth's worth
    bit = np.clip((whole - R) / .0015, 0, 1); hole = lambda p: np.clip(noise(np.stack([p[..., 0], p[..., 0] * 0, p[..., 1]], -1) * 150) * 2.4 - 1.10, 0, 1); crumb, crust = rgb('#e3cfa2'), rgb('#7a4a26')
    with m.at((.010, .0068, -.012), yaw=28):                 # it lies on its face: the top of the loaf is away from you
        rows, tone = [], []
        for k, y, t in ((0, .0126, 0), (.22, .0127, 0), (.42, .0128, 0), (.60, .0127, 0), (.76, .0127, 0), (.89, .0127, 0), (.95, .0124, .5), (.99, .0112, 1), (1, .0090, 1), (1, .0030, 1), (.985, .0004, 1)): p = d * (R * k)[:, None]; h_ = hole(p); rows.append(np.column_stack([p[:, 0], y - .0006 * h_ * (t < .4), -p[:, 1]])); f = (t * (1 - bit))[:, None]; tone.append((crumb * (1 - .22 * h_ * (t < .9))[:, None] * (1 - f) + crust * (.80 + .45 * noise(np.column_stack([p, p[:, 0] * 0 + y]) * 90))[:, None] * f))
        V, K = np.array(rows), np.array(tone); I = lambda A: np.concatenate([np.stack([A[:-1, :-1], A[1:, :-1], A[1:, 1:]], 2).reshape(-1, 3, 3), np.stack([A[:-1, :-1], A[1:, 1:], A[:-1, 1:]], 2).reshape(-1, 3, 3)]); dn = np.array([1, 1, 1, 1, 1, 1, .85, .5, 0, 0, -.3])[:, None]; N = np.stack([d[:, 0] * (1 - np.abs(dn)), np.broadcast_to(dn, (len(V), n + 1)), -d[:, 1] * (1 - np.abs(dn))], -1); P, N, K = I(V), norm(I(N)), I(K); ok = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) > 1e-10; m.tris(P[ok], N[ok], K[ok], PLAIN, solid=False)
    for i in range(16):
        a, e, s = g.uniform(0, TAU), r * .60 * g.uniform(.1, 1) ** .5, g.uniform(.0014, .0036)
        with m.at((e * C(a), .0070 + s * .4, e * Sn(a)), yaw=g.uniform(0, 90), pitch=g.uniform(0, 60)): m.box((s * 1.4, s, s), tint('#c0935a', g, .7, 1.2), PLAIN, .0003, solid=False)
    laid(m)

def laid(m):                   # the fork on a plate: tines in the hollow, handle over the rim towards the eater's right
    with m.at((-.0258, .0181, .045), yaw=38, pitch=-3.3): fork(m)

def left(m, rng, meal=True):
    """For a table: a place laid and used, knife beside it. Its middle at the origin, the eater at +z."""
    plate(m, rng)
    if not wet(m): supper(m, rng)
    else: laid(m)
    with m.at((.150, 0, .01), yaw=-6): knife(m)
def mug(m, rng, c='#a8433a', seg=30):
    """Enamelled tin: dark at the lip, white inside, chipped where it's been dropped."""
    o = dict(solid=False); d = np.asarray(rgb(c)) * .30
    m.lathe([(0, .002), (.033, .002), (.035, 0), (.0375, .0015), (.0390, .006), (.0400, .030), (.0415, .078)], c, METAL, seg, **o); m.lathe([(.0398, .079), (.0385, .030), (.0370, .008), (.0330, .0045), (0, .0045)], '#d9d3c4', METAL, seg, flip=False, **o)
    m.lathe([(.0412, .0765), (.0428, .0780), (.0432, .0800), (.0422, .0820), (.0402, .0818), (.0394, .0795), (.0394, .0770)], d, METAL, seg, **o)
    q = np.asarray(curve([(.0407, .0675, 0), (.058, .0690, 0), (.0700, .0580, 0), (.0690, .0380, 0), (.0560, .0235, 0), (.0390, .0205, 0)], 4 if seg > 20 else 2)); m.tube(q, .0062, c, METAL, 10 if seg > 20 else 6, flat=.42, **o)
    for y in (.0675, .0205):
        with m.at((.0402, y, 0), roll=-90): m.lathe([(0, .0), (.0085, .0), (.0080, .0016), (0, .0020)], c, METAL, 12, **o)
    for i in range(3):
        a, y, q = rng.uniform(0, TAU), rng.uniform(.010, .018) if i else .070, rng.uniform(.0035, .0060); chip(m, lambda y: np.interp(y, [0, .0015, .006, .030, .078], [.0350, .0375, .0390, .0400, .0415]), a, y, q, rng)


def wax(m, r, y0, y1, rng, drips=5):
    """A candle that has burned: hollow at the top, run down its sides, its wick bent and black."""
    c = '#ddd0b2'; top = y1 - .006 * (r / .011); a0 = rng.uniform(0, TAU, drips); n = 20
    def f(u, v): t = u * TAU; e = np.where(v > .93, (v - .93) / .07, 0); return np.stack([(r * (1 + .03 * np.sin(t * 3 + v * 9))) * np.cos(t), y0 + (y1 - y0) * np.minimum(v, .985) + .10 * r * np.sin(t * 2 + 1) * e, (r * (1 + .03 * np.sin(t * 3 + v * 9))) * np.sin(t)], -1)
    m.grid(f, n, 6, c, PLAIN, solid=False); point_out(m, (0, (y0 + y1) / 2, 0)); m.lathe([(r * .99, y1 - .0025), (r * .93, y1), (r * .80, y1 - .0015), (r * .55, top - .001), (0, top - .002)], '#e8dcc0', PLAIN, n, solid=False, flip=False); inward(m); m.N[-1] = m.N[-1] * np.where((m.N[-1] @ m.stack[-1][0])[..., 1:2].mean(1, keepdims=True) < 0, -1, 1)
    for a in a0:
        L = rng.uniform(.18, .72) * (y1 - y0) * .8; w = r * rng.uniform(.14, .24); q = np.linspace(0, 1, 7); R = np.interp(q, [0, .12, 1], [r * .86, r * 1.0, r * 1.02]); m.tube(np.stack([R * np.cos(a + .10 * np.sin(q * 5)), y1 - .001 - L * q, R * np.sin(a + .10 * np.sin(q * 5))], 1), list(np.interp(q, [0, .1, .8, .93, 1], [w * .5, w, w * .9, w * 1.45, w * .5])), c, PLAIN, 6, solid=False)
    m.tube([(0, top - .003, 0), (.0004, top + .005, 0), (.0035, top + .011, .001)], [.0011, .0012, .0008], '#1e1b1a', CLOTH, 5, solid=False)

def candle(m, rng, h=.16, lit=False):
    """A chamber stick: a dish to catch the wax, a ring for a finger."""
    o = dict(solid=False); m.lathe([(0, .001), (.040, .001), (.052, .006), (.060, .0145), (.0625, .0155), (.0630, .0175), (.0605, .0180), (.050, .0095), (.038, .0045), (.018, .0040), (.0125, .009), (.0115, .020), (.0135, .027), (.0175, .030), (.0180, .0335), (.0135, .0345), (.0118, .0320)], BRASS, METAL, 30, **o)
    a = np.linspace(0, TAU, 21); m.tube(np.stack([.0765 + .0165 * np.cos(a), .0203 + .0165 * np.sin(a), a * 0], 1), .0032, BRASS, METAL, 8, flat=1.0, **o)
    wax(m, .0108, .010, h, rng)

def subject(what, X, Y, rng):
    """What a picture is of: colours at X, Y in -1..1."""
    C = np.zeros((*X.shape, 3)); put = lambda k, c: C.__setitem__(k, (rgb(c) * np.ones((*X.shape, 3)))[k] if isinstance(c, str) else c[k]); mix = lambda a, b, t: rgb(a) * (1 - np.clip(t, 0, 1))[..., None] + rgb(b) * np.clip(t, 0, 1)[..., None]
    n = fbm(np.stack([X * 1.3 + rng.uniform(0, 50), Y * 2.6, X * 0], -1).reshape(-1, 3), 3).reshape(X.shape); oval = lambda x, y, a, b: ((X - x) / a) ** 2 + ((Y - y) / b) ** 2; r = rng.uniform(0, 6)
    if what in ('valley', 'boat'):
        put(X < 9, mix('#e8c58c', '#6f9fb8', (Y + .1) * 1.1)); put((n > .55) & (Y > .15), mix('#f0dcc0', '#fff4e2', (n - .5) * 5))
    if what == 'valley':                                       # as it was, before the water
        for y, a, c, d in ((.12, .16, '#8aa0ad', '#a9b4b2'), (-.08, .12, '#6f8f6c', '#93a765'), (-.30, .08, '#7c9245', '#b3a748')):
            top = y + a * np.sin(X * 2.6 + r + y * 9); put(Y < top, mix(d, c, (top - Y) * 3 + n - .5))
        k = -.42 - (Y + .34) * 1.5; x = .35 * np.sin(Y * 7 + 1) * (.2 + np.clip(-.2 - Y, 0, 1)) + .15; put((Y < -.26) & (np.abs(X - x) < .02 + .22 * np.clip(-.26 - Y, 0, 1)), mix('#dfe6da', '#7fb0bd', n * 1.6 - .3))
        put((np.abs(X + .38) < .075) & (Y > -.36) & (Y < .22), mix('#d8c49f', '#fff3d6', (X + .46) * 8)); put((Y >= .22) & (Y < .22 + .30 * (1 - np.abs(X + .38) / .095)), '#a34a35')
        put((X > -.31) & (X < .02) & (Y > -.36) & (Y < -.16), '#ecd6ae'); put((X > -.34) & (X < .05) & (Y >= -.17) & (Y < -.02), '#b9573b')
        for x, h in ((-.62, .5), (-.74, .38), (.62, .62), (.74, .45)): put(oval(x, -.42 + h / 2, .055, h / 2) < 1, mix('#32513c', '#5d7a42', (X - x) * 9 + .5))
    elif what == 'boat':
        put(Y < -.12, mix('#93b9bd', '#2f6276', -(Y + .12) * 1.4)); put((Y < -.12) & (np.sin(Y * 46 + n * 14) > .72), '#cfdcd2'); put((Y < -.12) & (np.abs(X - .55) < .05 + n * .22) & (np.sin(Y * 38) > .0), '#f4cf86')
        put(oval(.55, .16, .11, .15) < 1, '#fbe3a4'); put((Y < -.06 + .07 * np.sin(X * 3 + r)) & (Y > -.13), '#6d8794')
        put((X > -.36) & (X < -.36 + .62 * (.82 - Y) / .98) & (Y > -.16) & (Y < .82), mix('#d9703f', '#efb060', (Y + X) * 1.1)); put((X < -.40) & (X > -.40 - .32 * (.6 - Y) / .7) & (Y > -.10) & (Y < .6), '#f3e7cd')
        put(np.abs(X + .38) < .014 + 0 * Y if False else (np.abs(X + .38) < .016) & (Y > -.2) & (Y < .88), '#54382a'); put((Y < -.18) & (Y > -.40 + .5 * (X + .22) ** 2) & (np.abs(X + .22) < .56), mix('#27485c', '#b8483a', (Y + .27) * 20))
    elif what == 'flowers':
        put(X < 9, mix('#274a4c', '#4f7a72', n * 1.6 - .3 + X * .25)); put(Y < -.55, mix('#8a5a34', '#c08a4e', n + X * .4)); put(oval(.20, -.66, .62, .10) < 1, '#5a3a26')
        put(oval(0, -.42, .27, .33) < 1, mix('#f1e7d2', '#6f96a8', (X + .1) * 2.6)); put((np.abs(X) < .15) & (Y > -.24) & (Y < .0), mix('#f1e7d2', '#6f96a8', (X + .06) * 5)); put(np.abs(Y + .42) < .03 + 0 * X if False else (np.abs(Y + .42) < .035) & (oval(0, -.42, .27, .33) < 1), '#2f5d86')
        for x, y in ((-.42, .12), (.40, .06), (-.12, .02), (.2, .3), (-.3, .45)): put(oval(x, y - .06, .20, .10) < 1, mix('#3f6338', '#7f9a4a', n * 1.8 - .4))
        for x, y, q in ((-.40, .34, .23), (.02, .52, .27), (.42, .36, .23), (.16, .13, .19), (-.20, .16, .17)):
            an = np.arctan2((Y - y) * .8, X - x); put(oval(x, y, q, q * 1.25) < .78 + .30 * np.cos(an * 9), mix('#d98a1f', '#f7cf4a', oval(x, y, q, q) * .7 + n - .4)); put(oval(x, y, q * .42, q * .52) < 1, '#5b3320')
    elif what == 'bread':                                     # a loaf, a blue jug and the end of a cheese
        put(X < 9, mix('#3b2f2a', '#6e5238', n * 1.5 - .5 - X * .5)); put(Y < -.28, mix('#8f8d84', '#e6ddc8', n * 1.3 - .1 - X * .35)); put((Y < -.28) & (np.abs((X * 1.1 + Y * .5 + 3) % .5 - .25) < .035), '#7d8f98'); put(oval(-.18, -.42, .74, .10) < 1, '#6d6659')
        put(oval(.52, .02, .25, .42) < 1, mix('#6f9dbb', '#1f4a68', (X - .34) * 2.4)); put((np.abs(X - .52) < .13) & (Y > .30) & (Y < .66), mix('#79a6c2', '#234e6c', (X - .40) * 4)); put(oval(.52, .66, .15, .045) < 1, '#173445'); put((np.abs(oval(.76, .22, .17, .20) - 1) < .32) & (X > .68), '#2c5a78'); put(oval(.44, .10, .035, .12) < 1, '#e6f0ee')
        put(oval(-.24, -.12, .56, .31) < 1, mix('#7a3f1a', '#e0a04a', (Y + .34) * 1.9 - X * .35 + n * .5 - .2))
        for x in (-.55, -.30, -.05, .16): put((np.abs(X - x - (Y + .1) * .45) < .032 + .03 * n) & (oval(-.24, -.10, .50, .25) < 1), '#f4dfae')
        put((X > -.96) & (X < -.52) & (Y > -.62 + (X + .96) * .1) & (Y < -.42 - (X + .52) * .35), mix('#c98a2c', '#f2cf6c', (Y + .62) * 4)); put((X > -.10) & (X < .62) & (np.abs(Y + .62 - X * .06) < .022), '#dfe3dc'); put((X > .56) & (X < .88) & (np.abs(Y + .62 - X * .06) < .040), '#2a1d16')
    elif what == 'cat':
        put(X < 9, mix('#c98f4a', '#e6bd74', n * 1.5 - .2 + Y * .3)); put(Y < -.45, mix('#7e2f35', '#b34a45', n * 1.4)); k = '#1d2226'; hi = mix('#15181b', '#48545c', (X * -1.2 + Y * .5 + n - .35))
        for q in (oval(.02, -.36, .40, .46), oval(-.04, .02, .27, .36), oval(-.08, .40, .25, .22), oval(.42, -.62, .36, .10)): put(q < 1, hi)
        for x in (-.24, .08): put((np.abs(X - x) < .085 * (.80 - Y) / .28) & (Y > .50) & (Y < .80), hi)
        for x in (-.18, .02): put(oval(x, .42, .055, .05) < 1, '#e8c63e'); put(oval(x, .42, .012, .045) < 1, k)
        put(oval(-.08, .33, .03, .022) < 1, '#c98a80'); put((np.abs(Y - .19 + .02 * X) < .035) & (np.abs(X + .07) < .20), '#b8433a')
    return C

def dabs(w, h, what, rng):
    """An oil, laid on in dabs, big ones first, then smaller where it isn't yet right."""
    k = 150 / max(w, h); nx, ny = int(w * k), int(h * k); X, Y = np.meshgrid((np.arange(nx) + .5) / nx * 2 - 1, (np.arange(ny) + .5) / ny * 2 - 1, indexing='ij')
    want = subject(what, X, Y, rng); have = np.ones_like(want) * rgb('#8d7350'); gx, gy = np.gradient(want.mean(2)); px, py = X * w / 2, Y * h / 2; P, C = [], []; z = .008
    eye = lambda c: np.sqrt(np.clip(c, 0, 1)); cover = [(x, y) for y in np.arange(-h / 2 + .006, h / 2, .017) for x in np.arange(-w / 2 + .01, w / 2, .042)]; rng.shuffle(cover)
    for size, most, off in ((.032, len(cover), 0), (.017, 260, .10), (.0085, 620, .13)):
        for g in range(most):
            if not off: q = np.ravel_multi_index((int(np.clip((cover[g][0] / w + .5 + rng.normal(0, .02)) * nx, 0, nx - 1)), int(np.clip((cover[g][1] / h + .5) * ny, 0, ny - 1))), (nx, ny))
            else:
                q = rng.integers(0, nx * ny, 24); e = np.abs(eye(want.reshape(-1, 3)[q]) - eye(have.reshape(-1, 3)[q])).sum(1); q = q[e.argmax()]
                if e.max() < off: continue
            a = math.atan2(gx.flat[q], -gy.flat[q]) if abs(gx.flat[q]) + abs(gy.flat[q]) > .004 else rng.normal(.25, .35); a += rng.normal(0, .22); d, o = np.array([math.cos(a), math.sin(a)]), np.array([px.flat[q], py.flat[q]])
            L, W = size * rng.uniform(1.1, 1.9), size * rng.uniform(.36, .55); c = np.clip(want.reshape(-1, 3)[q] * rng.uniform(.91, 1.09) + rng.normal(0, .010, 3), .004, 1); u = (px - o[0]) * d[0] + (py - o[1]) * d[1]; v = (py - o[1]) * d[0] - (px - o[0]) * d[1]
            have[(np.abs(u) < L * .8) & (np.abs(v) < W * .9)] = c; z += .000012
            R = [np.clip(o + d * x * L + np.array([-d[1], d[0]]) * y * W, (-w / 2, -h / 2), (w / 2, h / 2)) for x, y in ((-1, rng.normal(0, .3)), (-.7, -1), (.72, -1), (1, rng.normal(0, .5)), (.72, 1), (-.7, 1))]
            for i in range(1, 5): P.append([(*R[0], z), (*R[i], z), (*R[i + 1], z)]); C.append([c * .93, c, c * 1.05])
    return np.array(P), np.array(C)


def ghost(m, W, H, wall, z=.0040):
    """Something stood against a wall for years, and now it's gone: the wall as it was, W and H each way from the middle, and round it the dirt that stopped at the edge."""
    j0 = len(m.P); k = rgb(wall) if isinstance(wall, str) else np.asarray(wall); q = lambda e: [(-W - e, -H - e), (W + e, -H - e), (W + e, H + e), (-W - e, H + e)]; P, C_ = [], []
    m.quad(*[(*p, z) for p in q(0)], np.minimum(k * 1.10 + .01, 1), PLASTER, (0, 0, 1), solid=False)
    for e0, e1, c0, c1 in ((0, .012, .60, .74), (.012, .10, .74, 1.)):
        A, B = q(e0), q(e1); y = z + .0004
        for i in range(4): j = (i + 1) % 4; P += [[(*A[i], y), (*B[i], y), (*B[j], y)], [(*A[i], y), (*B[j], y), (*A[j], y)]]; C_ += [[k * c0, k * c1, k * c1], [k * c0, k * c1, k * c0]]
    m.tris(P, np.tile((0., 0., 1.), (len(P), 3, 1)), np.array(C_), PLASTER, solid=False); m.refine(j0, lambda k: .2)

def picture(m, rng, w=.5, h=.38, what='valley', style=None, crooked=None, wall=None):
    """In a frame, hung on z = 0 from a nail. what: valley, boat, flowers, cat, bread, or elder, which is a print. crooked: degrees it has slipped; wall: the wall's colour, to show the clean patch where it used to hang."""
    r = own(rng); style = style or dict(valley='gilt', boat='black', flowers='painted', cat='plain', bread='lapped', elder='plain')[what]; t = dict(gilt=.052, black=.034, painted=.040, plain=.026, lapped=.030)[style]; c = dict(gilt=OAK, black='#2a211c', painted='#c9c3a4' if what != 'cat' else '#6f8f86', plain=WALNUT, lapped=DRIFT)[style]; d = .034
    ny = h / 2 + t + .075; a = r.normal(0, .9) if crooked is None else crooked
    if wall is not None:                                      # thirty years of smoke and then of lake stopped at its edge
        ghost(m, w / 2 + t * .97, h / 2 + t * .97, wall)
    m.tube([(0, ny - .003, -.004), (0, ny, .014)], .0022, IRONL, METAL, 6, solid=False); nail(m, (0, ny, .013), 2, 1, .006, IRONL)
    with m.at((0, ny, 0), roll=a):
        with m.at((0, -ny, 0)):
            for s in (-1, 1): m.tube([(0, ny + .002, .009), (s * w * .30, h / 2 + t * .7, .006)], .0011, '#6a5a3c', PLAIN, 4, solid=False)          # the string
            if what == 'elder': elder(m, w, h, r)
            else:
                m.quad((-w / 2, -h / 2, .006), (w / 2, -h / 2, .006), (w / 2, h / 2, .006), (-w / 2, h / 2, .006), '#8d7350', PLAIN, solid=False); P, C_ = dabs(w, h, what, r); keep = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) > 1e-7; m.tris(P[keep], np.tile((0., 0., 1.), (keep.sum(), 3, 1)), C_[keep], PLAIN, solid=False)
            frame(m, w, h, c, t, d, style)

def elder(m, w, h, rng):
    """A botanist's print of elder: a spray of leaves, berries hanging, its name beneath."""
    s = min(w / .40, h / .50); flat = lambda P, c, z: m.tris([[(*q, z) for q in t] for t in P], np.tile((0., 0., 1.), (len(P), 3, 1)), c, PLAIN, solid=False)
    m.grid(lambda u, v: np.stack([(u - .5) * w, (v - .5) * h, u * 0 + .006], -1), 8, 8, lambda V: rgb('#e9ddbc') * (1.02 - .30 * np.clip(noise(V * 9 + 3) - .45 + .9 * np.clip(-V[..., 1] / h - .2, 0, 1), 0, 1))[..., None] , PLAIN, solid=False)          # foxed, and stained where the water stood in the frame
    x0, y0 = w / 2 - .022, h / 2 - .022
    for a, b, c, d in ((-x0, -y0, x0, -y0 + .0015), (-x0, y0 - .0015, x0, y0), (-x0, -y0, -x0 + .0015, y0), (x0 - .0015, -y0, x0, y0)): flat([[(a, b), (c, b), (c, d)], [(a, b), (c, d), (a, d)]], '#5b4a35', .0066)
    def stroke(p, q0, q1, c, z=.007): p = np.asarray(p, float) * s; d = norm(np.gradient(p, axis=0)); n = np.column_stack([-d[:, 1], d[:, 0]]) * np.linspace(q0, q1, len(p))[:, None] * s / 2; A, B = p + n, p - n; flat([[B[i], B[i + 1], A[i + 1]] for i in range(len(p) - 1)] + [[B[i], A[i + 1], A[i]] for i in range(len(p) - 1)], c, z)
    def leaf_(x, y, a, L, z):
        u = np.array([C(math.radians(a)), Sn(math.radians(a))]); v = np.array([-u[1], u[0]]); t = np.array([0, .14, .34, .58, .82, 1]); hw = np.array([0, .13, .195, .165, .075, 0]) * L; o = np.array([x, y]) * s; mid = o + u * (t * L * s)[:, None] + v * (.05 * L * s * np.sin(t * 3.1))[:, None]
        for sg, c in ((1, '#5f7f45'), (-1, '#3f6136')): e = mid + v * (sg * hw * s)[:, None]; T = [[mid[i], e[i], e[i + 1]] for i in range(5)] + [[mid[i], e[i + 1], mid[i + 1]] for i in range(5)]; flat(T, tint(c, rng, .9, 1.12), z)
        for g in (.3, .5, .7): i = np.array([np.interp(g, t, mid[:, k]) for k in (0, 1)]); [stroke(np.stack([i, i + (u * .16 + v * sg * .15 * (1.2 - g)) * L * s]) / s, .0011, .0006, '#8fa86a', z + .0003) for sg in (-1, 1)]
    stem = curve([(-.105, -.115, 0), (-.05, -.03, 0), (-.012, .06, 0), (.012, .135, 0)], 5)[:, :2]; stroke(stem, .0065, .0035, '#7a6a48')
    side = curve([(-.050, -.03, 0), (.02, -.005, 0), (.075, -.012, 0)], 4)[:, :2]; stroke(side, .004, .0025, '#7a6a48')
    for i, (x, y, a, L) in enumerate(((.012, .135, 78, .092), (.004, .115, 28, .098), (.000, .110, 134, .100), (-.016, .058, 160, .108), (-.012, .062, 8, .098), (-.052, -.03, 176, .096), (-.078, -.072, 206, .078))): leaf_(x, y, a, L, .0074 + i * .0007)
    P0 = np.array([.075, -.012])
    for k, a in enumerate(np.linspace(-118, -28, 6)):
        e = P0 + np.array([C(math.radians(a)), Sn(math.radians(a))]) * .052; stroke(np.stack([P0, e]), .002, .0012, '#8a3f4a', .0072)
        for b in np.linspace(-62, 62, 4):
            f = e + np.array([C(math.radians(a + b)), Sn(math.radians(a + b))]) * rng.uniform(.016, .026); stroke(np.stack([e, f]), .0012, .0008, '#8a3f4a', .0074); rr = rng.uniform(.0062, .0080)
            for c, dx, r_, z in ((rng.choice(['#2b1f33', '#3a2440', '#241a2c']), 0, rr, .0120), ('#8f86a8', -.0020, rr * .26, .0124)): o = (f + dx * np.array([1, -1])) * s; g = np.arange(9) * TAU / 8; flat([[o, o + r_ * s * np.array([C(g[i]), Sn(g[i])]), o + r_ * s * np.array([C(g[i + 1]), Sn(g[i + 1])])] for i in range(8)], c, z)
    lettered(m, 'SAMBUCUS NIGRA', 0, -h / 2 + .040 * s, .0155 * s, lambda V: np.ones(V.shape) * rgb('#4a3d30'), .0072, gap=.2)

def dresser(m, rng, W=1.25, color=None):
    """Cupboard below, plate rack above, painted once by somebody who liked tulips."""
    r = own(rng); wt = wet(m); D = .42; j0 = len(m.P); color = color or (r.choice(['#5f8496', '#7f9a7c', '#8a4a3c']) if W < 1.2 else '#5f8496'); pale = '#d8cba6'; c = lambda: tint(color, r, .93, 1.05); ajar = r.uniform(16, 34) if wt else 0
    m.box((W, .84, D), WOODC, WOOD, pos=(0, .42, 0)); drop(m)
    for s in (-1, 1): plank(m, (.03, .84, D - .02), color, (s * (W / 2 - .015), .42, 0), r, .005, 0, solid=False); plank(m, (.028, 1.08, .20), color, (s * (W / 2 - .014), 1.42, -D / 2 + .10), r, .005, 0, solid=False)
    m.box((W - .05, .78, .02), WOODD, WOOD, 0, pos=(0, .43, -D / 2 + .012), solid=False); m.box((W - .06, .05, D - .06), WOODD, WOOD, .004, pos=(0, .05, 0), solid=False)
    for y, h in ((.632, .030), (.786, .030), (.083, .022)): m.box((W - .06, h, .022), c(), WOOD, 0, pos=(0, y, D / 2 - .021), solid=False)          # rails between doors, drawers and top
    for y0, y1 in ((.09, .62), (.645, .775)): m.box((.034, y1 - y0, .020), c(), WOOD, 0, pos=(0, (y0 + y1) / 2, D / 2 - .0225), solid=False)
    m.box((W - .06, .016, D - .08), PINE, WOOD, 0, pos=(0, .34, -.02), solid=False)          # a shelf inside
    dw = W / 2 - .034
    for s in (-1, 1):
        with m.at((s * (W / 2 - .022), .355, D / 2 - .010), yaw=(ajar if s > 0 else 0)):
            with m.at((-s * dw / 2, 0, 0)):
                panel(m, dw, .52, color, (0, 0, 0), r, frame=.055, back=color); w, h = dw / 2 - .052, .52 / 2 - .052; e = .0145
                m.quad((-w + .038, -h + .038, e), (w - .038, -h + .038, e), (w - .038, h - .038, e), (-w + .038, h - .038, e), pale, PAINT, (0, 0, 1), solid=False); posy(m, 0, -.005, e + .0006, .30, r)
                with m.at((-s * (dw / 2 - .028), .02, .020), pitch=90): turned(m, [(.007, 0), (.006, .012), (.014, .018), (.012, .026), (0, .028)], WALNUT, 9, solid=False)
                for y in (-.18, .18): m.tube([(s * dw / 2, y - .025, .012), (s * dw / 2, y + .025, .012)], .0055, IRONB, METAL, 6, solid=False)
        o = r.uniform(.05, .11) if wt and s < 0 else .004; q = r.uniform(2, 4) if o > .01 else 0                    # one drawer has swollen and stuck half out
        with m.at((s * (dw / 2 + .012), .710, D / 2 - .010 + o), yaw=q, roll=-q * .4):
            m.box((dw - .008, .118, .020), c(), WOOD, .005, fine=True, solid=False); m.box((dw - .060, .082, .003), pale, PAINT, 0, pos=(0, 0, .0105), solid=False)
            for x in (-.11, .11):
                with m.at((x, 0, .011), pitch=90): turned(m, [(.007, 0), (.006, .010), (.013, .016), (.011, .023), (0, .025)], WALNUT, 9, solid=False)
            if o > .01: [m.box((.012, .085, .20), PINE, WOOD, 0, pos=(x * (dw / 2 - .014), 0, -.11), solid=False) for x in (-1, 1)]; m.box((dw - .03, .008, .20), PINE, WOOD, 0, pos=(0, -.036, -.11), solid=False)
    plank(m, (W + .05, .028, D + .04), PINE, (0, .855, .01), r, .007, 0, solid=False)
    for i in range(6): plank(m, ((W - .05) / 6 - .003, 1.06, .012), pale, (-(W - .05) / 2 + (i + .5) * (W - .05) / 6, 1.41, -D / 2 + .008), r, .003, 0, solid=False)
    m.box((W - .03, 1.06, .004), '#2a2019', WOOD, 0, pos=(0, 1.41, -D / 2 - .001), solid=False)
    for y in (1.20, 1.55, 1.92): plank(m, (W - .05, .022, .19), color, (0, y, -D / 2 + .10), r, .005, 0, solid=False); m.box((W - .06, .016, .010), PINE, WOOD, 0, pos=(0, y + .045, -D / 2 + .185), solid=False) if y < 1.9 else None
    for k, o in enumerate((.015, .032)): m.box((W + o * 2, .022, .21 + o), color, WOOD, .005, pos=(0, 1.945 + k * .021, -D / 2 + .10 + o * .5), fine=True, solid=False)
    n = int((W - .16) / .235); rim = r.choice(['#3a5f73', '#a8433a']); lost = int(r.integers(n)), int(r.integers(n))
    for row, y in enumerate((1.211, 1.561)):
        for i in range(n):
            x = (i - (n - 1) / 2) * (W - .28) / max(n - 1, 1)
            if i == lost[row]:
                if row == 0:                                   # this one slid down and lies flat
                    with m.at((x, y, -D / 2 + .10), roll=0): plate(m, r, .085, CHALK, rim, seg=20)
                continue
            with m.at((x + r.normal(0, .004), y + .112, -D / 2 + .075), pitch=76, roll=r.normal(0, 1)): plate(m, r, .108, CHALK, rim, seg=22)
    for i, x in enumerate(np.linspace(-W / 2 + .16, W / 2 - .16, 5)):          # cups on hooks under the shelf
        with m.at((x, 1.189, -D / 2 + .135)):
            m.tube([(0, .001, 0), (0, -.012, 0), (0, -.020, .008), (0, -.026, 0), (0, -.020, -.008)], .0016, BRASS, METAL, 5, solid=False)
            if i == 3: continue
            with m.at((0, -.0275, 0), yaw=90 + r.normal(0, 9)):
                with m.at(roll=62 + r.normal(0, 5)):
                    with m.at((-.0700 + .0032, -.050, 0)): mug(m, r, ['#a8433a', '#d8c69c', '#3a5f73', '#3a5f73', '#a8433a'][i], seg=14)
    with m.at((W * .22, .87, -.04)): jar(m, r, 1.6)
    with m.at((-W * .30, .87, .03), yaw=r.uniform(0, 90)): mug(m, r, '#3a5f73', seg=22)
    if wt: silt(m, -W / 2 + .03, -D / 2 + .02, .02, D / 2 - .02, r, .026, 'lb', 11, .34, y=.869); stood(m, j0, r.uniform(.05, .08))

def herbs(m, rng):
    """A bundle hung head down from the origin. The lake has had most of what was on it; a stalk is a stalk."""
    c = rng.choice(['#6f7d45', '#8a7f4a', '#7d6a80', '#5e7350']); bare = wet(m); r = own(rng); kind = int(r.integers(3)); ty = -.115; n = 18; wide = (.040, .085, .060)[kind]          # a tight sheaf, umbels, one that has lost half
    m.tube([(0, 0, 0), (.004, ty * .55, .002), (.010, ty - .002, 0)], .0024, '#a89468', LAID, 5, solid=False); t = np.linspace(0, TAU * 3, 31); m.tube(np.stack([.0135 * np.cos(t), ty - .006 + t / TAU * .0042, .0135 * np.sin(t)], 1), .0021, '#a89468', LAID, 4, solid=False)
    for g in (-1, 1): m.tube([(.013, ty, 0), (.021, ty - .012, .006 * g), (.019 + .004 * g, ty - .034, .011 * g)], .0017, '#a89468', LAID, 4, solid=False)
    for i in range(n):
        a = i * 2.39996 + r.normal(0, .2); q = math.sqrt((i + .5) / n); d = np.array([C(a), 0, Sn(a)]); s = np.array([-d[2], 0, d[0]]); L = r.uniform(.20, .34) * (1 - .22 * q); out = wide * q * r.uniform(.8, 1.2); bow = r.normal(0, .010)
        if kind == 2 and d[0] < -.15: L *= .45
        P = lambda f: d * (.0105 * q + out * np.maximum(f, 0) ** 1.35) + s * bow * math.sin(min(max(f, 0), 1) * 2.6) + (0, ty - L * f, 0); col = tint('#66563c' if bare else mix('#6d6a3e', c, .4), r, .72, 1.25)
        f = (-(r.uniform(.03, .06) / L), 0, .34, .68, 1); p = np.array([P(e) for e in f]); p[0] = p[1] * (.75, 0, .75) + (0, p[0][1], 0); m.tube(p, [.0021, .0021, .0018, .0014, .0008], col, CLOTH, 4, solid=False)
        for k in range(int(r.integers(1, 3))):               # side shoots, and what still hangs on them
            f0 = r.uniform(.38, .95); b = r.uniform(0, TAU); o = P(f0); e = o + np.array([C(b) * .8, -.9, Sn(b) * .8]) * r.uniform(.016, .042); m.tube([o, e], [.0010, .0006], col, CLOTH, 3, solid=False); u = r.random()
            if u < (.24 if bare else .75):                    # a leaf, shrivelled along its rib
                x = norm(e - o); y = norm(np.cross(x, (0, 1, .1))); z = np.cross(x, y); W = r.uniform(.004, .008); LL = r.uniform(.016, .030); m.grid(lambda u_, v_: e + x * (u_[..., None] * LL) + y * ((v_ - .5) * 2 * W * np.sin(np.clip(u_ * .92 + .08, 0, 1) * math.pi) ** .7)[..., None] + z * (np.abs(v_ - .5) * W * 1.6 + .006 * u_ ** 2)[..., None], 2, 2, tint('#6b5b3a' if bare else c, r, .7, 1.2), CLOTH, True, solid=False)
            elif u < (.42 if bare else 1): m.ball(r.uniform(.0035, .0055), tint('#7a6644' if bare else c, r, .8, 1.25), CLOTH, tuple(e), 1.3, 5, 4, solid=False)

def smashed(m, w, h, frame, rng):
    """What is left of a sash's bars and panes when something the size of a horse has put its head through: stubs that end in splinters, teeth of glass in the putty, and bits along the sill. The opening is centred on x, its foot at y = 0, the sash at z = -.2."""
    raw = '#a48b6b'
    def stub(p, d, l, a, b):                                  # a bar a wide and b deep, from p along d, torn across
        p, d = np.array(p, float), np.array(d, float); s = np.array([d[1], d[0], 0.]) * a / 2; z = np.array([0, 0, b / 2]); n = 5; u = np.linspace(-1, 1, n); e = l + rng.uniform(-.012, .012, n) + .030 * rng.random(n) * np.array([.3, 1, .4, 1, .3])
        m.box(tuple(np.abs(d) * l + np.abs(s) * 2 + np.abs(z) * 2), frame, WOOD, .006, pos=tuple(p + d * l / 2), solid=False)
        for i in range(n - 1):                                # splinters of clean wood
            u0, u1 = u[i], u[i + 1]; t = p + d * (e[i] + .022 + .05 * rng.random() ** 2) + s * (u0 + u1) / 2 * .9 + z * rng.uniform(-.7, .7); q = [p + d * (l - .004) + s * x * .86 + z * y * .8 for x, y in ((u0, -1), (u1, -1), (u1, 1), (u0, 1))]; c = (q[0] + q[2]) / 2
            T = [(q[k], q[(k + 1) % 4], t) for k in range(4)]; N = [norm(np.cross(b_ - a_, c_ - a_)) for a_, b_, c_ in T]; N = [v if v @ ((a_ + b_) / 2 - c) > 0 else -v for v, (a_, b_, c_) in zip(N, T)]; m.tris(T, [[v] * 3 for v in N], rgb(raw) * rng.uniform(.8, 1.12), WOOD, solid=False)
    top, foot = rng.uniform(.10, .24), rng.uniform(.05, .13); stub((0, h - .03, -.2), (0, -1, 0), top + .03, .05, .06); stub((0, .03, -.2), (0, 1, 0), foot, .05, .06)
    for q in (.36, .7):
        for s in (-1, 1): stub((s * (w / 2 - .05), h * q, -.2), (-s, 0, 0), rng.uniform(.035, .12), .045, .05)
    def shard(P):
        P = np.array(P, float); c = rgb('#9fb0ac') * rng.uniform(.85, 1.1)
        for s in (1, -1): m.tris([[P[0], P[1], P[2]]], [[(0, 0, s)] * 3] if np.ptp(P[:, 2]) < .01 else [[(0, s, 0)] * 3], c, GLASS, solid=False)
    for s in (-1, 1):                                         # still in the putty, up the sides and in the corners
        x = s * (w / 2 - .058)
        for y in (*rng.uniform(.08, h * .33, 2), *rng.uniform(h * .40, h * .66, 1), *rng.uniform(h * .74, h - .1, 2)):
            l = rng.uniform(.05, .16); shard([(x, y - l * .6, -.205), (x - s * rng.uniform(.04, .15), y + rng.uniform(-.03, .03), -.205), (x, y + l * .6, -.205)])
        for y, t in ((.058, 1), (h - .058, -1)): a, b = rng.uniform(.07, .21, 2); shard([(x, y, -.205), (x - s * a, y, -.205), (x, y + t * b, -.205)])
    for _ in range(int(rng.integers(3, 7))):                  # and on the sill outside
        x, z, a = rng.uniform(-w / 2 + .1, w / 2 - .1), rng.uniform(-.075, .13), rng.uniform(0, TAU); r = rng.uniform(.012, .045, 3); shard([(x + r[k] * math.cos(a + k * 2.1), .0125, z + r[k] * math.sin(a + k * 2.1)) for k in range(3)])


def mortar(m, rng):
    """Turned stone, its lip worn smooth and pinched to pour."""
    prof = [curve([(*q, 0) for q in p], 2) for p in ([(0, 0), (.054, 0), (.059, .004), (.059, .012), (.050, .020), (.043, .029), (.047, .042), (.062, .064), (.075, .088), (.082, .107), (.0845, .117), (.0830, .1215), (.0785, .1225)], [(.0785, .1225), (.0745, .1185), (.0700, .104), (.0600, .082), (.0440, .062), (.0240, .052), (0, .050)])]; prof = np.concatenate([prof[0], prof[1][1:]])[:, :2]
    def f(u, v): q = prof[np.round(v * (len(prof) - 1)).astype(int)]; t = u * TAU; e = np.exp(-((t - math.pi) / .30) ** 2) * np.clip((q[..., 1] - .075) / .04, 0, 1); r = q[..., 0] * (1 + .16 * e); return np.stack([r * np.cos(t), q[..., 1] - .006 * e, r * np.sin(t)], -1)
    m.grid(f, 60, len(prof) - 1, '#cbc4b4', STONE, solid=False); q = local(m, -1); k = q[..., 1] < .003; m.N[-1] = m.N[-1] * (-1 if (m.N[-1] @ m.stack[-1][0])[k][:, 1].mean() > 0 else 1)          # in one piece, foot to lip to bowl
    with m.at((.012, .062, .004), roll=-34, yaw=20): m.lathe([(0, 0), (.012, .001), (.0185, .007), (.0200, .016), (.0170, .028), (.0115, .044), (.0098, .080), (.0105, .125), (.0140, .138), (.0148, .148), (.0120, .157), (.006, .161), (0, .162)], '#d3ccbc', STONE, 22, solid=False)

def ladder(m, rng, h=2.6, w=.42):
    """Rails from one pole split down the middle, rungs driven through them and wedged."""
    rng.random(int(h / .30) + 1); rng = np.random.default_rng(int(h * 100))          # what the room draws after it stays where it was
    rail = tint(WOODL, rng, .9, 1.0); X = lambda s, y: s * w / 2 * (1 - .10 * y / h) + .006 * math.sin(y * 2.1 + s) * (0 < y < h)
    for s in (-1, 1):
        a = np.linspace(math.pi / 2, math.pi * 1.5, 9); n = 13; P, N, U, V = [], [], [], []                       # flat side inwards
        sec = lambda y: [(X(s, y) - s * .004 - s * r * math.cos(q) * 1.0, y, r * 1.05 * math.sin(q)) for r in (.033 - .006 * y / h + .0012 * math.sin(y * 9 + s),) for q in a]
        rows = [np.array(sec(h * k / n)) for k in range(n + 1)]
        for A, B in zip(rows, rows[1:]):
            for k in range(len(a)):
                k1 = (k + 1) % len(a); nn = [np.array([-s * math.cos(a[q]), 0, math.sin(a[q])]) if k1 else np.array([-s, 0, 0.]) for q in (k, k1)]
                P += [[A[k], A[k1], B[k1]], [A[k], B[k1], B[k]]]; N += [[nn[0], nn[1], nn[1]], [nn[0], nn[1], nn[0]]]; U += [[A[k][1], A[k1][1], B[k1][1]], [A[k][1], B[k1][1], B[k][1]]]; V += [[k * .012, (k + 1) * .012, (k + 1) * .012], [k * .012, (k + 1) * .012, k * .012]]
        for R_, ny in ((rows[0], -1), (rows[-1], 1)):
            for k in range(1, len(a) - 1): P.append([R_[0], R_[k], R_[k + 1]]); N.append([(0, ny, 0)] * 3); U.append([R_[q][0] for q in (0, k, k + 1)]); V.append([R_[q][2] for q in (0, k, k + 1)])
        P, N = np.array(P), np.array(N, float); e = (np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]) * N.mean(1)).sum(1) < 0; P[e] = P[e][:, ::-1]; N[e] = N[e][:, ::-1]; U, V = np.array(U), np.array(V); U[e] = U[e][:, ::-1]; V[e] = V[e][:, ::-1]
        m.tris(P, N, rail, WOOD, 0, False, (U, V))
    for i in range(int(h / .28) - 1):
        y = .30 + i * .28; x = abs(X(1, y)) + .034; d = rng.normal(0, .004); t = np.array([-x, -x + .035, -x + .05, -x * .4, 0, x * .4, x - .05, x - .035, x]); worn = [.0125, .0125, .0145, .0175, .0165 - .002 * rng.random(), .0175, .0145, .0125, .0125]
        m.tube(np.stack([t, y + d * t / x, t * 0], 1), worn, tint(WOODC, rng, .9, 1.12), WOOD, 12, solid=False)
        for s in (-1, 1): m.box((.004, .019, .0045), WOODD, WOOD, 0, pos=(s * (x + .001), y + d * s, 0), solid=False)                       # the wedge
        if i in (0, int(h / .28) - 2): m.tube([(-x + .012, y - .035, 0), (x - .012, y - .035, 0)], .0045, IRONB, METAL, 7, solid=False); [m.box((.006, .017, .017), IRONB, METAL, .002, pos=(s * (x - .006), y - .035, 0), solid=False) for s in (-1, 1)]

def wallmap(m, rng, w=1.3, h=.95):
    """A roller map: the valley, with the river as it was. Hangs on z = 0."""
    for y in (0, -h): m.tube([(-w / 2 - .05, y, .03), (w / 2 + .05, y, .03)], .016, WOODC, WOOD, 9, solid=False); [m.ball(.022, WOODC, WOOD, (s * (w / 2 + .06), y, .03), seg=9, rings=6, solid=False) for s in (-1, 1)]
    m.tube([(-w / 4, 0, .03), (0, .13, .01), (w / 4, 0, .03)], .003, ROPE, LAID, 4, solid=False); nail(m, (0, .13, .004))
    bend = lambda i: .5 + .12 * np.sin(i * 7) + .035 * np.sin(i * 17 + 1); town_ = [(x, bend(a_) + b_ + dy) for a_, b_, n in ((.55, -.05, 9), (.16, .10, 4), (.83, .11, 5), (.36, -.27, 3)) for _ in range(n) for x, dy in [(a_ + rng.normal(0, .022), rng.normal(0, .020))]]
    lie = lambda x, y: .032 + .010 * np.sin((x / w + .5) * 5 - y / h * 2); I, J = (lambda P: P[..., 0] / w + .5), (lambda P: -P[..., 1] / h); off = lambda P: (J(P) - bend(I(P))) * h
    hgt = lambda P: fbm(np.stack([I(P) * 5, J(P) * 4, I(P) * 0 + 2], -1), 3) * .5 + np.abs(J(P) - bend(I(P))) * 1.1; edge = lambda P: np.minimum(w / 2 - np.abs(P[..., 0]), h / 2 - np.abs(P[..., 1] + h / 2))
    low = lambda P: (J(P) - bend(I(P)) - .09 - .02 * np.sin(I(P) * 23)) * h; over = lambda P: (I(P) - .34 - .10 * np.sin(J(P) * 6 + 1)) * w          # one road along the river, one over the hill
    nu, nv = 48, 35; u, v = np.meshgrid(np.linspace(-w / 2, w / 2, nu + 1), np.linspace(0, -h, nv + 1), indexing='ij'); G_ = np.stack([u, v, u * 0], -1); T = np.concatenate([np.stack([G_[:-1, 1:], G_[1:, 1:], G_[1:, :-1]], 2).reshape(-1, 3, 3), np.stack([G_[:-1, 1:], G_[1:, :-1], G_[:-1, :-1]], 2).reshape(-1, 3, 3)])
    # printed colours are cut out along their edges, so they stay sharp with your nose to them: a border, the river, the roads, five heights and their contours
    for e in (.052, .0575): T = carve(carve(carve(carve(T, lambda P: w / 2 - e - P[..., 0]), lambda P: w / 2 - e + P[..., 0]), lambda P: -e - P[..., 1]), lambda P: h - e + P[..., 1])
    k = edge(T.mean(1)) > .0575; rim, T = T[~k], T[k]; steps = (.36, .45, .54, .64, .76); lines = np.arange(.33, 1.0, .07)
    for f, s in ((off, .0062), (low, .0026), (over, .0026)): T = carve(carve(T, lambda P: f(P) - s), lambda P: f(P) + s)
    for q in steps: T = carve(T, lambda P: hgt(P) - q)
    for q in lines: T = carve(carve(T, lambda P: hgt(P) - q + .0014), lambda P: hgt(P) - q - .0014)
    c = T.mean(1); g = hgt(c); col = np.array([rgb(q) for q in ('#9dac74', '#b3b87c', '#c8b87a', '#c2a469', '#b08a5a', '#9c7450')])[np.searchsorted(steps, g)]; col[np.abs(g[:, None] - lines).min(1) < .0018] *= .72
    for f, s, q in ((over, .0026, '#8c3f34'), (low, .0026, '#8c3f34'), (off, .0062, '#4f7f9c')): col[np.abs(f(c)) < s] = rgb(q)
    e = edge(rim.mean(1)); T = np.concatenate([T, rim]); col = np.concatenate([col, np.where((e < .052)[:, None], rgb('#e6d9b6'), rgb('#4a4038'))])
    age = lambda P: ((.95 + .08 * noise(np.stack([I(P) * 15, J(P) * 12, I(P) * 0 + 6], -1))) * (1 - .10 * np.exp(-((I(P) * w % .31 - .155) / .008) ** 2)))[..., None]; curl = lambda T: np.concatenate([T[..., :2], lie(T[..., 0], T[..., 1])[..., None] + T[..., 2:]], -1); m.tris(curl(T), np.tile((0., 0., 1.), (len(T), 3, 1)), col[:, None] * age(T), CLOTH, solid=False)
    j = len(m.P); ink = '#3b332d'; inked = lambda V: rgb(ink) * np.ones((*V.shape[:-1], 1))
    for x, y in town_: x, y = (x - .5) * w, -y * h; q = .0065; m.tris([[(x - q, y - q, .0005), (x + q, y - q, .0005), (x + q, y + q, .0005)], [(x - q, y - q, .0005), (x + q, y + q, .0005), (x - q, y + q, .0005)]], np.tile((0., 0., 1.), (2, 3, 1)), '#7e2f28', PLAIN, solid=False)
    for word_, x, y, s in (('THE VALLEY', -.36, -.125, .034), ('LONG HILL', -.155, -.30, .016), ('LANDING', .43, -.625, .015), ('CHURCH', .07, -.255, .015), ('MILL', .165, -.335, .015)): lettered(m, word_, x, y, s, inked, .0006, .11, 1.0)
    x, y = .40, -.845                                         # a scale of miles, and which way is north
    for q in range(4): m.tris([[(x + q * .035, y, .0006), (x + q * .035 + .035, y, .0006), (x + q * .035 + .035, y + .006, .0006)], [(x + q * .035, y, .0006), (x + q * .035 + .035, y + .006, .0006), (x + q * .035, y + .006, .0006)]], np.tile((0., 0., 1.), (2, 3, 1)), ink if q % 2 == 0 else '#e6d9b6', PLAIN, solid=False)
    x, y = .53, -.14; m.tris([[(x - .012, y - .035, .0006), (x, y - .024, .0006), (x, y + .035, .0006)], [(x, y - .024, .0006), (x + .012, y - .035, .0006), (x, y + .035, .0006)]], np.tile((0., 0., 1.), (2, 3, 1)), np.array([rgb(ink)] * 3 + [rgb('#8c3f34')] * 3).reshape(2, 3, 3), PLAIN, solid=False); lettered(m, 'N', x, y + .042, .016, inked, .0006, .12, 1.0)
    M, t_ = m.stack[-1]; s = M[:, 0] @ M[:, 0]
    for i in range(j, len(m.P)): q = local(m, i); q[..., 2] += lie(q[..., 0], q[..., 1]); m.P[i] = q * s @ M.T + t_          # printed on the sheet, however it hangs
    m.grid(lambda u, v: np.stack([(u - .5) * w, -v * h, .029 + .010 * np.sin(u * 5 + v * 2)], -1), 10, 6, '#cbbd98', CLOTH, solid=False)          # its back is plain linen

def globe(m, rng, r=.13):
    """A schoolroom globe: countries in faded inks, a brass meridian, tilted as it should be, one ocean worn pale by fingers."""
    turned(m, [(0, 0), (.088, 0), (.092, .004), (.092, .012), (.084, .018), (.066, .022), (.040, .030), (.020, .042), (.013, .056), (.018, .064), (.013, .072), (.011, .088)], WALNUT, 28, solid=False); y = .093 + .012 + r + .006; spin = own(rng).uniform(0, 360)
    with m.at((0, y, 0), roll=-23.5):
        a = np.radians(np.linspace(-90, 90, 25)); q = lambda R: np.stack([R * np.cos(a), R * np.sin(a), a * 0], 1)
        m.tube(q(r + .010), .0055, BRASS, METAL, 10, solid=False)
        for s in (-1, 1): m.tube([(0, s * (r - .002), 0), (0, s * (r + .016), 0)], .0035, BRASS, METAL, 10, solid=False); m.ball(.0062, BRASS, METAL, (0, s * (r + .017), 0), seg=10, rings=6, solid=False)
        with m.at(yaw=spin):
            m.grid(lambda u, v: np.stack([r * np.sin(v * math.pi) * np.cos(u * TAU), r * np.cos(v * math.pi), r * np.sin(v * math.pi) * np.sin(u * TAU)], -1), 84, 42, '#ffffff', PLAIN, solid=False); T = local(m, -1); [getattr(m, l).pop() for l in 'PNCKSG']; T = T[np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) > 1e-10]
            T = carve(carve(carve(finer(T, lambda P: np.abs(ashore(P)) < 1.5), ashore), lambda P: ashore(P) + 1.3), lambda P: ashore(P) - .55); c = T.mean(1); land = ashore(c); g = np.random.default_rng(11); cuts = [(norm(g.normal(0, 1, 3)), g.uniform(-.55, .55), 7 * i) for i in range(9)]; side = lambda P, q: norm(P) @ q[0] - q[1] + .16 * (noise(norm(P) * 4.3 + q[2]) - .5)          # sea, a dark band along the shore, its line, then countries
            for q in cuts: keep = ashore(T.mean(1)) < .5; T = np.concatenate([T[keep], carve(T[~keep], lambda P: side(P, q))])
            c = T.mean(1); land = ashore(c); code = sum((side(c, q) > 0).astype(int) << i for i, q in enumerate(cuts))
            inks = np.stack([rgb(q) for q in ('#cfa94e', '#b5604e', '#8b9c55', '#cf8a55', '#a07a9a', '#e2d3a8', '#d99c7c')]); ink = inks[(code * 2654435761 % 4294967296 >> 9) % 7]; ice = (np.degrees(np.arcsin(norm(c)[:, 1])) < -66) | ((np.degrees(np.arcsin(norm(c)[:, 1])) > 61) & (np.abs(np.degrees(np.arctan2(-c[:, 2], c[:, 0])) + 42) < 26))
            col = np.where((land > .5)[:, None], np.where(ice[:, None], rgb('#e6dfcb'), ink), np.where((land > 0)[:, None], rgb('#4b4238'), np.where((land > -1.35)[:, None], rgb('#4d7686'), rgb('#7fa3a4')))); col = np.repeat(col[:, None], 3, 1) * (.90 + .20 * fbm(T * 30, 2))[..., None]; m.tris(T, norm(T), col, PLAIN, solid=False)
            for k in range(6): b = math.pi * k / 6; t = np.linspace(0, TAU, 145); m.tube(np.stack([np.cos(t) * C(b), np.sin(t), np.cos(t) * Sn(b)], 1) * (r + .0001), .0005, '#5d6664', PLAIN, 3, solid=False)
            for e in (-60, -30, 0, 30, 60): t = np.linspace(0, TAU, 145); R = r * C(math.radians(e)); m.tube(np.stack([R * np.cos(t), t * 0 + r * Sn(math.radians(e)), R * np.sin(t)], 1), .0005 if e else .0010, '#5d6664' if e else '#8a3b30', PLAIN, 3, solid=False)
    m.tube([(0, .088, 0), (.004, .100, 0)], .008, BRASS, METAL, 10, solid=False)
HAND = {'s': ([[(.80, .88), (.45, 1.0), (.18, .78), (.48, .52), (.76, .26), (.42, .0), (.08, .16)]], .92), 'a': ([[(.85, .75), (.5, 1), (.12, .6), (.2, .1), (.55, .03), (.85, .5)], [(.87, 1), (.85, .2), (1.0, 0), (1.18, .15)]], 1.15), 'd': ([[(.85, .75), (.5, 1), (.12, .6), (.2, .1), (.55, .03), (.85, .5)], [(.9, 2), (.85, .2), (1.0, 0), (1.18, .15)]], 1.15), 'e': ([[(.08, .45), (.7, .62), (.55, .98), (.22, .88), (.08, .45), (.35, .01), (.88, .25)]], .85), 'i': ([[(.15, 1), (.14, .2), (.3, 0), (.48, .15)], [(.17, 1.45), (.21, 1.52)]], .45), 'l': ([[(.02, .15), (.42, 1.3), (.38, 1.98), (.18, 1.6), (.16, .25), (.32, 0), (.52, .15)]], .5), 'm': ([[(.1, 1), (.12, 0)], [(.12, .55), (.36, 1), (.52, .75), (.52, 0)], [(.52, .55), (.78, 1), (.94, .75), (.93, .15), (1.08, 0), (1.25, .15)]], 1.22),
        'n': ([[(.1, 1), (.12, 0)], [(.12, .55), (.42, 1), (.62, .75), (.6, .15), (.76, 0), (.92, .15)]], .9), 'o': ([[(.55, .98), (.2, .85), (.1, .4), (.4, .02), (.78, .3), (.75, .8), (.45, .98), (.7, .85), (1.0, .9)]], .95), 'r': ([[(.1, 1), (.12, 0)], [(.12, .5), (.34, .95), (.62, .9)]], .66), 'w': ([[(.05, 1), (.1, .25), (.3, .02), (.52, .3), (.56, .85)], [(.56, .5), (.7, .05), (.95, .2), (1.02, .95), (1.2, .85)]], 1.15), 'y': ([[(.1, 1), (.15, .35), (.42, .15), (.72, .45)], [(.78, 1), (.76, -.3), (.5, -.95), (.18, -.75), (.55, -.25), (.95, .1)]], .92), 't': ([[(.3, 1.7), (.26, .2), (.42, 0), (.62, .15)], [(.02, 1.12), (.58, 1.16)]], .6), 'h': ([[(.12, 2), (.12, 0)], [(.12, .55), (.42, 1), (.62, .75), (.6, .15), (.76, 0), (.92, .15)]], .9), 'k': ([[(.12, 2), (.12, 0)], [(.62, 1), (.16, .5)], [(.28, .6), (.72, 0)]], .75),
        'M': ([[(.05, 0), (.25, 1.9)], [(.25, 1.9), (.78, .55)], [(.78, .55), (1.32, 1.9)], [(1.32, 1.9), (1.42, .2), (1.58, 0), (1.75, .15)]], 1.8), 'T': ([[(-.05, 1.75), (.5, 1.95), (1.25, 1.85)], [(.62, 1.92), (.55, .3), (.35, 0), (.05, .2)]], 1.05), '2': ([[(.1, 1.5), (.42, 1.9), (.8, 1.5), (.5, .8), (.05, .05)], [(.05, .05), (.92, .08)]], 1.1), '4': ([[(.6, 1.9), (.05, .72)], [(.05, .72), (1, .7)], [(.72, 1.25), (.7, 0)]], 1.15), '5': ([[(.85, 1.88), (.22, 1.86)], [(.22, 1.86), (.14, 1.08), (.52, 1.2), (.86, .82), (.78, .28), (.42, .02), (.06, .22)]], 1.1), '6': ([[(.8, 1.9), (.32, 1.35), (.1, .6), (.32, .03), (.7, .08), (.85, .5), (.6, .95), (.18, .7)]], 1.1), '7': ([[(.05, 1.8), (.92, 1.85)], [(.92, 1.85), (.3, 0)]], 1.1), '8': ([[(.5, 1), (.15, 1.42), (.45, 1.9), (.8, 1.45), (.5, 1), (.1, .5), (.45, .02), (.86, .5), (.5, 1)]], 1.1), '9': ([[(.8, 1.5), (.45, 1.9), (.1, 1.4), (.4, 1), (.8, 1.45), (.76, .5), (.45, 0)]], 1.1), 'x': ([[(.1, .9), (.75, .1)], [(.75, .9), (.1, .1)]], .95), '=': ([[(.05, .75), (.85, .78)], [(.05, .35), (.85, .38)]], 1.05)}

def written(m, text, x, y, h, w, z, c, slope=.22, run=0.0):
    """A line in a schoolteacher's hand from x, an `o` h high."""
    for ch in text:
        if ch == ' ': x += .75 * h; continue
        S, adv = HAND[ch]
        for s in S: stroke(m, [(x + (a + b * slope) * h, y + b * h + run * (x + a * h)) for a, b in s], w, z, c, 4)
        x += adv * h

def blackboard(m, rng, w=2.8, h=1.2):
    """Against z = 0, its middle at the origin: the last lesson, half of it wiped. Where the water would come to, and tomorrow."""
    r = own(rng); j0 = len(m.P); slate = rgb('#2f4a40'); base = lambda V: slate * (.86 + .34 * fbm(V * (2.1, 2.1, 0) + 3, 3) + .10 * np.clip(-V[..., 1] / h - .2, 0, 1))[..., None]; z = .0265; cx, cy = .52, -.02
    SW = [((.10, -.46), (.52, .06), (1.24, .26)), ((.06, -.30), (.46, .22), (1.18, .42)), ((.30, -.50), (.72, -.10), (1.30, .08)), ((.74, -.50), (1.0, -.30), (1.33, -.14)), ((.30, .16), (.62, .34), (1.05, .48))]; half = .078
    paths = [np.asarray(curve([(*q, 0) for q in s], 70))[:, :2] for s in SW]
    def wiped(V):                                             # 1 where the duster went
        a = np.zeros(V.shape[:-1])
        for p in paths: d = np.sqrt(((V[..., None, :2] - p) ** 2).sum(-1)).min(-1); a = np.maximum(a, np.clip((half * 1.02 - d) / (half * .22), 0, 1))
        return a[..., None]
    m.box((w, h, .008), '#6b5139', WOOD, 0, pos=(0, 0, .004), solid=False); [m.box((.0018, h, .0004), '#1f3029', PLAIN, 0, pos=(x, 0, .0256), solid=False) for x in (-w / 6, w / 6)]
    gs = [np.r_[0, r.uniform(.06, .30, 11), 0] for _ in paths]
    def dust(V):                                              # the smear itself, in streaks: how much chalk is where
        a = np.zeros(V.shape[:-1])
        for p, g in zip(paths, gs):
            D = V[..., None, :2] - p; e = np.sqrt((D ** 2).sum(-1)); i = e.argmin(-1); d = norm(np.gradient(p, axis=0))[i]; q = np.take_along_axis(D, i[..., None, None], -2)[..., 0, :]; lat = q[..., 1] * d[..., 0] - q[..., 0] * d[..., 1]; along = q[..., 0] * d[..., 0] + q[..., 1] * d[..., 1]; t = i / (len(p) - 1)
            a = np.maximum(a, np.interp(lat / half, np.linspace(-1, 1, 13), g) * np.interp(t + .10 * (noise(V * (0, 24, 0) + 3) - .5), [0, .14, .55, .98], [0, 1, .75, 0]) * (np.abs(along) < .03))
        return a[..., None]
    m.grid(lambda u, v: np.stack([(u - .5) * w, (v - .5) * h, u * 0 + .0255], -1), int(w / .015), int(h / .015), lambda V: mix(base(V), rgb('#c9cdc2'), dust(V)), PLAIN, solid=False)          # on the board itself: a sheet of its own would come and go through it
    def chalk(c, by=.86): return lambda V: (lambda a, k: k * (1 - a) + (base(V) * .55 + k * .45 * .75) * a)(wiped(V) * by, rgb(c) * (.78 + .30 * noise(V * 90))[..., None])
    W, B, Y = chalk('#e4e2d6'), chalk('#8fb4c4'), chalk('#dcb765'); X, L = -1.30, .0068
    written(m, 'Monday', X + .02, .40, .056, L, z, W); stroke(m, [(X + .02, .345), (X + .30, .35), (X + .56, .338)], L, z, W)
    ox, oy = -1.22, -.44                                      # the valley, and the line she drew over it
    stroke(m, [(ox, oy + .34), (ox + .12, oy + .50), (ox + .20, oy + .44), (ox + .33, oy + .66)], L, z, W, 5, .012); stroke(m, [(ox + .33, oy + .66), (ox + .44, oy + .52), (ox + .56, oy + .30), (ox + .66, oy + .08), (ox + .80, oy + .02), (ox + 1.16, oy + .02)], L, z, W, 5, .012); stroke(m, [(ox + .98, oy + .40), (ox + 1.08, oy + .54), (ox + 1.16, oy + .60)], L, z, W, 5, .01)
    P_ = lambda q, c=W, k=1: [stroke(m, [q[i], q[i + 1]], L * k, z, c) for i in range(len(q) - 1)]
    tx = ox + .86; P_([(tx, oy + .03), (tx, oy + .27), (tx + .045, oy + .37), (tx + .09, oy + .27), (tx + .09, oy + .03)]); P_([(tx, oy + .27), (tx + .09, oy + .27)]); P_([(tx + .045, oy + .37), (tx + .045, oy + .42)]); P_([(tx + .025, oy + .40), (tx + .065, oy + .40)])
    for hx, s in ((ox + .72, .07), (tx + .12, .085), (tx + .23, .06)): P_([(hx, oy + .025), (hx, oy + .025 + s), (hx + s * .55, oy + .025 + s * 1.6), (hx + s * 1.1, oy + .025 + s), (hx + s * 1.1, oy + .025)]); P_([(hx, oy + .025 + s), (hx + s * 1.1, oy + .025 + s)])
    stroke(m, [(ox + .60 + i * .055, oy + .235 + (.010 if i % 2 else -.006)) for i in range(11)], L * 1.3, z + .0003, B, 4)
    for q in (.16,): stroke(m, [(ox + .67 + i * .05, oy + q + (.006 if i % 2 else -.004)) for i in range(3)], L * .8, z + .0003, B, 4)
    P_([(ox + .99, oy + .245), (ox + 1.02, oy + .215), (ox + 1.12, oy + .215), (ox + 1.15, oy + .247)], Y); P_([(ox + 1.07, oy + .22), (ox + 1.07, oy + .34)], Y); P_([(ox + 1.07, oy + .34), (ox + 1.13, oy + .25), (ox + 1.07, oy + .25)], Y)          # and a boat on it
    for i, (s, n_) in enumerate((('6 x 7 =', '42'), ('6 x 8 =', '48'), ('6 x 9 =', ''))): written(m, s, .02, .40 - i * .15, .042, L * .9, z, W, .10); written(m, n_, .36, .40 - i * .15, .042, L * .9, z, Y, .10)
    written(m, 'Tomorrow we will', -.02, -.36, .066, L * 1.1, z, W, run=.02)
    frame(m, w, h, OAK, .06, .045); m.box((w - .1, .022, .10), OAK, WOOD, .006, pos=(0, -h / 2 - .058, .075), solid=False, fine=True); m.box((w - .1, .012, .010), OAK, WOOD, 0, pos=(0, -h / 2 - .043, .119), solid=False)
    y = -h / 2 - .047
    for x, L_, c, a in ((-.70, .062, CHALK, 4), (-.60, .028, CHALK, 50), (.10, .045, '#8fb4c4', -12), (.23, .036, '#dcb765', 9), (.28, .018, CHALK, -40)):
        with m.at((x, y + .0055, .078 + r.normal(0, .006)), yaw=a): m.tube([(-L_ / 2, 0, 0), (L_ / 2, 0, 0)], .0055, c, PLAIN, 8, solid=False)
    with m.at((.74, y, .076), yaw=14): m.box((.145, .022, .050), OAK, WOOD, .006, pos=(0, .036, 0), fine=True, solid=False); [m.box((.142, .0055, .049), c, CLOTH, .002, pos=(0, .003 + i * .0058, 0), solid=False) for i, c in enumerate(('#b9b7a8', '#6a6f6a', '#8d5347', '#4e5a60'))]          # the duster where she put it down
    for x0, x1 in ((-.85, -.45), (.0, .40), (.55, 1.05)): silt(m, x0, .035, x1, .112, r, .0022, 'b', 8, .1, '#cfcdbf', y=y)
    m.refine(j0, lambda k: .16 if k == PLAIN else .5)                               # houses lean and bulge: all of it has to bend together, or its back comes through the lesson

LANDS = [[(-17, 15), (-13, 28), (-6, 35), (10, 37), (20, 31), (32, 31), (35.5, 21), (42, 11.5), (51, 12), (42, -1), (40, -15), (35, -24), (27, -34), (18, -34), (12, -17), (9, -1), (9, 4), (-4, 5), (-13, 8)], [(44, -17), (50, -14), (48, -25), (44, -24)],
    [(-9, 37), (-9, 43), (-2, 43), (-4, 48), (3, 51), (8, 54), (8, 57), (11, 56), (11, 54), (20, 54.5), (22, 59), (29, 60), (22, 61), (25, 65), (18, 61), (18, 57), (13, 55.5), (11, 59), (5, 59), (6, 62), (14, 68), (26, 71), (41, 67), (34, 66), (38, 64), (45, 67), (60, 69), (70, 73), (80, 73), (104, 77), (113, 74), (140, 72), (160, 70), (180, 68), (190, 66), (178, 62), (164, 60), (162, 56), (157, 51), (156, 58), (160, 61), (143, 59), (136, 54), (140, 48), (131, 43), (128, 39), (129, 35), (126, 35), (125, 39), (121, 40), (118, 38), (122, 37), (119, 35), (122, 30), (115, 22), (108, 21), (106, 19), (109, 12), (105, 9), (100, 13), (103, 2), (101, 3), (98, 9), (97, 16), (91, 22), (86, 20), (80, 15), (80, 10), (77, 8), (73, 17), (72, 21), (67, 25), (57, 26), (50, 30), (48, 30), (51, 25), (56, 25), (59, 22), (52, 16), (45, 13), (41, 21), (36.5, 28.5), (34, 31), (36, 36), (28, 37), (27, 40), (31, 41), (41, 41), (37, 45), (31, 46), (28, 43), (26, 40.5), (23, 40), (23, 37), (21, 38), (19, 42), (14, 45), (12, 44), (18, 40), (16, 38), (12, 42), (9, 44), (3, 42.5), (0, 39), (-2, 37), (-5, 36)],
    [(-5, 50), (1, 51), (0, 53.5), (-2, 56), (-3, 58.5), (-6, 57), (-3, 54), (-5, 52)], [(-10, 52), (-6, 52), (-6, 55), (-9, 54.5)], [(-24, 65), (-18, 63.4), (-14, 65), (-16, 66.4)], [(130, 32), (135, 34), (140, 35), (142, 40), (145, 43.5), (141, 45), (140, 40), (136, 36.5), (131, 34)], [(95, 5), (105, -5), (104, -6), (97, 2)], [(109, 1), (117, 7), (118, 1), (115, -4), (110, -2)], [(131, -1), (141, -2.5), (150, -10), (143, -9), (138, -8), (133, -4)], [(120, 18), (125, 8), (122, 13)],
    [(114, -22), (122, -18), (129, -15), (136, -12), (141, -17), (143, -11), (146, -19), (153, -26), (150, -37), (146, -39), (140, -38), (135, -34), (130, -32), (124, -33), (115, -34)], [(173, -35), (178, -38), (174, -41), (167, -46), (172, -41)],
    [(-168, 66), (-156, 71), (-128, 70), (-110, 68), (-95, 68), (-94, 60), (-92, 57), (-82, 55), (-79, 51), (-79, 55), (-77, 62), (-70, 61), (-65, 58), (-56, 52), (-66, 50), (-60, 46), (-66, 44), (-70, 42), (-75, 39), (-76, 35), (-81, 31), (-80, 26), (-83, 29), (-90, 30), (-97, 27), (-97, 21), (-91, 18.5), (-87, 21), (-88, 16), (-83, 14), (-83, 10), (-78, 9), (-83, 8), (-95, 16), (-105, 20), (-112, 29), (-110, 23), (-115, 30), (-121, 35), (-124, 41), (-124, 48), (-135, 58), (-151, 60), (-162, 55), (-158, 59), (-165, 61)],
    [(-45, 60), (-53, 66), (-58, 75), (-70, 78), (-35, 83), (-18, 78), (-22, 71), (-38, 65)], [(-65, 62), (-78, 70), (-85, 73), (-75, 73), (-62, 67)], [(-84, 22), (-74, 20), (-80, 23)], [(-78, 8), (-72, 12), (-60, 10), (-50, 1), (-35, -6), (-39, -16), (-48, -26), (-57, -37), (-65, -42), (-67, -50), (-69, -55), (-74, -52), (-73, -38), (-70, -18), (-81, -5), (-78, 2)]]

def ashore(P):
    """How far inland a point of the ball is, in degrees; less than nothing is sea."""
    d = norm(P); la, lo = np.degrees(np.arcsin(np.clip(d[..., 1], -1, 1))), np.degrees(np.arctan2(-d[..., 2], d[..., 0])); best = -72 - la + 5 * noise(d * 5)          # the ice at the foot
    for L in LANDS:
        A = np.array(L, float); B = np.roll(A, -1, 0); mid = (A[:, 0].min() + A[:, 0].max()) / 2; x = (lo - mid + 180) % 360 - 180 + mid; q = np.maximum(np.cos(np.radians(la)), .05); D = np.full(la.shape, 1e9); inside = np.zeros(la.shape, bool)
        near = (x > A[:, 0].min() - 25) & (x < A[:, 0].max() + 25) & (la > A[:, 1].min() - 12) & (la < A[:, 1].max() + 12); px, py, k = x[near], la[near], q[near]; dn, ins = np.full(px.shape, 1e9), np.zeros(px.shape, bool)
        for (ax, ay), (bx, by) in zip(A, B):
            ux, uy, vx, vy = (bx - ax) * k, by - ay, (px - ax) * k, py - ay; t = np.clip((ux * vx + uy * vy) / (ux * ux + uy * uy + 1e-9), 0, 1); dn = np.minimum(dn, np.hypot(vx - ux * t, vy - uy * t)); ins ^= ((ay > py) != (by > py)) & (px < (bx - ax) * (py - ay) / (by - ay + 1e-12) + ax)
        D[near] = dn; inside[near] = ins; best = np.maximum(best, np.where(inside, D, -D))
    return best + .9 * (noise(d * 23) - .5)

def satchel(m, rng, c=None, look=None):
    """A school bag hung by its strap from the origin, against z = 0. look: buckle (saddle-stitched leather), or blue (a cloth one with a drawing in it)."""
    r = own(rng); look = look or r.choice(['buckle', 'buckle', 'blue']); c = tint(c or ('#3f688c' if look == 'blue' else r.choice(['#7a4a30', '#5f3a26', '#8d5a34'])), r, .92, 1.08); W, H, D, y0 = .31, .225, .078, -.665; dk, th = c * .62, rgb('#c9b48a'); o = dict(solid=False); blue = look == 'blue'
    if blue: W, H, D = .30, .250, .066
    def body(u, v):                                          # soft: it bellies out at the front and sags at the foot
        t = u * TAU; g = lambda q, p: np.sign(q) * np.abs(q) ** p; w = W / 2 * (1 + .030 * np.sin(v * math.pi)); x = w * g(np.cos(t), .28); z = np.maximum(D / 2 * g(np.sin(t), .42) * (1 + .22 * np.sin(np.clip(v * 1.25, 0, 1) * math.pi) * np.cos(np.clip(x / w, -1, 1) * 1.4)), -D / 2)
        return np.stack([x, y0 + v * H + .010 * (1 - np.cos(x / w * 1.4)) * (1 - v) - (.016 * np.cos(x / w * 1.45) * v ** 3 if blue else 0), z + D / 2 + .008], -1)
    hide = lambda V, k=c: k * (.84 + .30 * fbm(V * 16 + 3, 3))[..., None]
    m.grid(body, 40, 10, hide, CLOTH, **o); point_out(m, (0, y0 + H / 2, D / 2)); m.box((W * .90, .010, D * .70), dk, CLOTH, .004, pos=(0, y0 + .008, D / 2 + .006), fine=True, **o)
    zf = lambda x, y: D + .008 + D / 2 * .22 * np.sin(np.clip((y - y0) / H * 1.25, 0, 1) * math.pi) * np.cos(np.clip(x / (W / 2), -1, 1) * 1.4)
    hx = W / 2 + .004; top_ = y0 + H; k = .017; st = [(-hx, top_ - .075, .047), (-hx - .001, top_ - .01, .047), (-hx * .96, top_ + .05, .046), (-hx * .5, (top_ - .02) * .5, .038), (-k * 1.05, -k - .012, .036), (-k * .72, -k * .30, .036), (0, 0, .036), (k * .72, -k * .30, .036), (k * 1.05, -k - .012, .036), (hx * .5, (top_ - .02) * .5, .038), (hx * .96, top_ + .05, .046), (hx + .001, top_ - .01, .047), (hx, top_ - .075, .047)]
    strap(m, st, .026, (0, 0, 1), dk * 1.15 if not blue else rgb('#8b6a44'), .0034, n=5)          # over the peg and down both sides, straight with the weight
    for s in (-1, 1): [m.ball(.0042, BRASS, METAL, (s * (hx + .0018), top_ - a, .047), seg=8, rings=5, squash=1, solid=False) for a in (.030, .062)]
    if blue:
        m.grid(lambda u, v: (lambda q: np.stack([q[..., 0] * .985, q[..., 1] - v * .10, (q[..., 2] - D / 2 - .008) * .93 + D / 2 + .008], -1))(body(u, u * 0 + 1)), 40, 2, c * .42, CLOTH, True, **o); q = body(np.linspace(0, 1, 41), np.ones(41)); m.tube(q, .0032, '#d9cba6', CLOTH, 6, **o)          # its mouth, bound in tape
        x0, x1, p0, p1 = -.105, .105, y0 + .030, y0 + .150; pk = lambda u, v: (lambda x, y: np.stack([x, y - .004 * np.cos((u - .5) * 3) * v, zf(x, y) + .003 + .0045 * np.sin(u * math.pi) * v], -1))(x0 + (x1 - x0) * u, p0 + (p1 - p0) * v); m.grid(pk, 10, 6, lambda V: hide(V, c * .90), CLOTH, True, **o)          # a pocket on the front, stitched on three sides
        e = [(.03, .97 - i * .0725) for i in range(14)] + [(.03 + i * .0588, .03) for i in range(1, 17)] + [(.97, .03 + i * .0725) for i in range(14)]; e = np.array(e); Q = pk(e[:, 0], e[:, 1]) + (0, 0, .0012); [m.tube([a + (b - a) * .15, a + (b - a) * .7], .0009, th, CLOTH, 4, **o) for a, b in zip(Q, Q[1:])]
        m.grid(lambda u, v: pk(u, .93 + .10 * v) + (0, 0, .0016), 10, 1, '#d9cba6', CLOTH, True, **o); st_ = lambda a: [(.034 * (1 if i % 2 == 0 else .42) * Sn(i * math.pi / 5 + a), .034 * (1 if i % 2 == 0 else .42) * C(i * math.pi / 5 + a)) for i in range(11)]; ctr = np.array([-.045, y0 + .088]); zz = float(zf(np.array(-.045), np.array(y0 + .088))) + .0094; S = st_(.15); m.tris([[(*ctr, zz + .0005), (*(ctr + S[i]), zz), (*(ctr + S[i + 1]), zz)] for i in range(10)], np.tile((0., 0., 1.), (10, 3, 1)), '#d9a441', CLOTH, **o)          # somebody sewed a star on
        with m.at((-.052, top_ - .055, .050), roll=9, pitch=-4):          # a drawing, going home
            sheet = lambda u, v: np.stack([(u - .5) * .165, v * .215 - .06, .010 * np.sin(u * 2.6 - .4) + .014 * np.clip(v - .72, 0, 1) ** 1.3 * 2.2], -1); m.grid(sheet, 8, 10, lambda V: rgb('#ece3cc') * (.92 + .10 * noise(V * 22))[..., None], PLAIN, True, **o); j = len(m.P)
            B = lambda pts, w, c, n=4: stroke(m, pts, w, 0, c, n)
            m.tris([[(-.062, .010, 0), (-.005, .010, 0), (-.005, .055, 0)], [(-.062, .010, 0), (-.005, .055, 0), (-.062, .055, 0)]], np.tile((0., 0., 1.), (2, 3, 1)), '#d9a441', PLAIN, **o); m.tris([[(-.070, .054, .0002), (.003, .054, .0002), (-.033, .092, .0002)]], np.tile((0., 0., 1.), (1, 3, 1)), '#b5523f', PLAIN, **o); m.tris([[(-.040, .010, .0002), (-.026, .010, .0002), (-.026, .036, .0002)], [(-.040, .010, .0002), (-.026, .036, .0002), (-.040, .036, .0002)]], np.tile((0., 0., 1.), (2, 3, 1)), '#4f7488', PLAIN, **o)
            a = np.linspace(0, TAU, 13); m.tris([[(.048, .118, 0), (.048 + .015 * C(p_), .118 + .015 * Sn(p_), 0), (.048 + .015 * C(q_), .118 + .015 * Sn(q_), 0)] for p_, q_ in zip(a, a[1:])], np.tile((0., 0., 1.), (12, 3, 1)), '#e0a93a', PLAIN, **o); [B([(.048 + .019 * C(p_), .118 + .019 * Sn(p_)), (.048 + .027 * C(p_), .118 + .027 * Sn(p_))], .0022, '#e0a93a') for p_ in a[:-1:2] + .2]
            B([(.022, .058), (.022, .040), (.018, .012)], .0024, '#2f3440'); B([(.010, .050), (.022, .044), (.036, .054)], .0022, '#2f3440'); B([(.022 + .008 * C(p_), .065 + .008 * Sn(p_)) for p_ in a], .0020, '#2f3440', 2); B([(-.074, .006), (-.02, .009), (.04, .004), (.074, .008)], .0060, '#6f9a52'); B([(-.060, .135), (-.045, .142), (-.036, .134), (-.022, .143), (-.008, .134)], .0022, '#4f7488')
            for i in range(j, len(m.P)):                            # laid onto the curl of the sheet
                R, t = m.stack[-1]; q = local(m, i); u, v = q[..., 0] / .165 + .5, (q[..., 1] + .06) / .215; m.P[i] = (sheet(u, v) + np.stack([q[..., 0] * 0, q[..., 0] * 0, q[..., 2] + .0006], -1)) @ R.T + t
        with m.at((.075, top_ - .12, .034), roll=-6): m.box((.030, .235, .0032), PINE, WOOD, 0, pos=(0, .10, 0), **o); [m.box((.010 if i % 5 == 0 else .006, .0008, .0002), INK, PLAIN, 0, pos=(.015 - (.005 if i % 5 == 0 else .003), .10 + i * .0075, .0018), **o) for i in range(15)]          # and a ruler
        if wet(m): m.grid(lambda u, v: body(u, v * .30) * (1.004, 1, 1.004), 40, 2, lambda V: mix(c, '#6d6450', .55) * (.8 + .4 * noise(V * 40))[..., None], CLOTH, **o); point_out(m, (0, y0 + H / 2, D / 2))
        return
    m.box((W * .97, .012, D * .9), c * .8, CLOTH, .004, pos=(0, y0 + H, D / 2 + .008), fine=True, **o)
    def flap(u, v, up=0.0):                                  # from the back, over the top, down the front, its corners cut round
        drop_ = .150 - .050 * np.abs(u * 2 - 1) ** 5; s = v * (D + .0205 + drop_ + .054); s_ = np.maximum(s - .054, 0) + .0195; b_ = np.clip((s - .038) / .016, 0, 1) * math.pi / 2; f = np.clip((s_ - D - .004) / .026, 0, 1); f = f * f * (3 - 2 * f); x = (u - .5) * (W - .006 + .016 * f); y = top_ + .0135 + .003 * np.sin(np.clip(s_ / (D + .02), 0, 1) * math.pi) - np.maximum(s_ - D - .012, 0); z = np.minimum(s_ - .004, D + .012)
        y = np.where(s < .054, top_ - .0345 + np.minimum(s, .038) + .010 * np.sin(b_), y); z = np.where(s < .054, .0055 + .010 * (1 - np.cos(b_)), z); back = np.cos(b_) * (s < .054)          # it is the back carried over: sewn on below, bent round, and down the front
        return np.stack([x, y + up * (1 - f) * (1 - back), z * (1 - f) - up * back + (zf(x, y) + .0065 + up - .020 * np.clip((np.abs(u * 2 - 1) - .84) / .16, 0, 1) ** 2) * f], -1)
    m.grid(flap, 22, 38, lambda V: hide(V, c * .92), CLOTH, True, **o); m.grid(lambda u, v: flap(u, v, -.0028), 22, 38, c * .66, CLOTH, True, **o)
    e = np.array([(0, v) for v in np.linspace(0, 1, 25)] + [(u, 1) for u in np.linspace(0, 1, 23)[1:]] + [(1, v) for v in np.linspace(1, 0, 25)[1:]]); a_, b_ = flap(e[:, 0], e[:, 1]), flap(e[:, 0], e[:, 1], -.0028); k_ = len(e) - 1; m.grid(lambda u, v: np.where(v[..., None] < .5, a_[np.round(u * k_).astype(int)], b_[np.round(u * k_).astype(int)]), k_, 1, c * .50, CLOTH, True, **o)          # as thick as leather is
    e = [(-.47, .52), *[(q, None) for q in np.linspace(-.47, .47, 23)], (.47, .52)]; X = np.array([(k + .5, (1 - .012 / .30) if v is None else v) for k, v in e]); Q = flap(X[:, 0], X[:, 1], .0016)
    for i in range(len(Q) - 1):                              # stitches
        L = np.linalg.norm(Q[i + 1] - Q[i]); k = max(1, int(L / .0085))
        for j in range(k): a, b = Q[i] + (Q[i + 1] - Q[i]) * (j + .2) / k, Q[i] + (Q[i + 1] - Q[i]) * (j + .75) / k; m.tube([a, b], .0009, th, CLOTH, 4, **o)
    loose = r.choice([-1, 1, 0])
    for s in (-1, 1):
        x = s * .085; z = lambda y: float(zf(np.array(x), np.array(y))) + .0110; pts = [(x, top_ - .030, .0038), (x, top_ + .004, .0036), (x, top_ + .0185, .0150), (x, top_ + .0195, D * .45), (x, top_ + .0170, D + .004), (x, top_ - .014, z(top_ - .02) + .001), (x, -.500, z(-.500)), (x, -.545, z(-.545))]
        strap(m, pts + ([(x, -.585, z(-.585) + .001), (x, -.628, z(-.628) + .003)] if s != loose else [(x + s * .003, -.575, z(-.575) + .010), (x + s * .008, -.600, z(-.6) + .022), (x + s * .012, -.635, z(-.63) + .026)]), .021, (1, 0, 0), dk * 1.1, .003)          # one of them never would stay done up
        zb = float(zf(np.array(x), np.array(-.585))) + (.0145 if s != loose else .0050); q = np.array([(-.0075, -.470), (.0075, -.470), (.0075, -.488), (-.0075, -.488), (-.0075, -.470), (.0075, -.488)])          # sewn to the flap with a box and a stroke through it
        for a, b in zip(q, q[1:]): [m.tube([(x + p[0], p[1], z(p[1]) + .0022) for p in (a + (b - a) * (j + .15) / 4, a + (b - a) * (j + .75) / 4)], .0008, th, CLOTH, 4, **o) for j in range(4)]
        for y in ((-.5985, -.6085, -.6185) if s != loose else (-.5985, -.609, -.6195)):          # and holes to choose from
            with m.at((x + (0 if s != loose else s * (.008 + (-.60 - y) * .11)), y, z(y) + (.0032 if s != loose else .0245 + (-.60 - y) * .11) + .0004), pitch=90): m.lathe([(.0018, 0), (0, .0003)], '#120d0a', PLAIN, 7, **o)
        if s == loose: strap(m, [(x, -.560, zb - .002), (x, -.625, zb - .003)], .021, (1, 0, 0), dk * 1.1, .003)
        for a, b in (((-.017, .012), (.017, .012)), ((.017, .012), (.017, -.012)), ((.017, -.012), (-.017, -.012)), ((-.017, -.012), (-.017, .012)), ((0, .012), (0, -.010))): m.tube([(x + a[0], -.585 + a[1], zb), (x + b[0], -.585 + b[1], zb)], .0021, BRASS, METAL, 7, **o)

def pegs(m, rng, L=1.4, n=5):
    """A row of turned pegs. Each point stands .02 to .10 out."""
    r = own(rng); m.box((L, .085, .022), PINE, WOOD, .006, pos=(0, 0, .011), fine=True, solid=False); [nail(m, (s * (L / 2 - .05), 0, .022), 2, 1, .006, IRONB) for s in (-1, 1)]; m.box((L - .01, .004, .0010), WOODC, WOOD, 0, pos=(0, .030, .0225), solid=False)
    for i in range(n):
        with m.at((-L / 2 + (i + .5) * L / n, 0, .02), pitch=78): turned(m, [(.017, 0), (.016, .004), (.0095, .010), (.009, .048), (.011, .056), (.0165, .064), (.0165, .070), (.012, .079), (0, .083)], OAK, 12, solid=False)

def oven(m, rng, W=2.2, H=1.9, D=1.25, up=2.87, lit=False):
    """A wood-fired bread oven, its mouth towards +z: brick, limewashed above, blacked where the smoke comes out. The logs dry underneath, the flue goes up through the ceiling at `up`."""
    r = own(rng); wt = wet(m); bh, bl = .085, .25; mw, my, mr, sp = .92, .98, .30, .06; z = D / 2; lw, lh = .55, 7 * bh          # mouth, its springing, and the hole for logs
    m.box((W, H, D), '#8a5a42', STONE, pos=(0, H / 2, 0)); drop(m); m.box((.80, up - H, .56), '#8a5a42', STONE, pos=(0, (H + up) / 2, z - .30)); drop(m)
    crown = my + sp + mr; mort = '#a39684'
    def look(P, brick):                                       # limewash over the brick, gone in patches, then soot
        x, y = P[..., 0], P[..., 1]; w = np.clip(1.5 - 2.6 * np.clip(noise(P * 3.1 + 7) - .36, 0, 1) - 1.2 * np.clip(noise(P * 9 + 3) - .5, 0, 1), 0, 1) * (y > 10.9 * bh); c = brick * (1 - w[..., None]) + rgb('#d9cdb6') * w[..., None]
        t = np.clip(y - (my + sp + mr * .4), 0, 9); s = np.clip(np.exp(-(np.abs(x) / (.46 + .30 * t)) ** 3) * np.exp(-(t / 1.10) ** 2) * 2.1 - .70 * noise(P * (9, 2.0, 9) + 4), 0, .965) * (y > my) * (P[..., 2] > z - .1); return c * (1 - s[..., None]) + rgb('#17120f') * s[..., None]
    def arc(y): t = np.clip((y - my - sp) / (mr + .115), 0, 1); return np.where(y < my + sp, mw / 2 + .115, (mw / 2 + .115) * np.sqrt(1 - t ** 2))
    B = []                                                    # bricks: where they are and how big
    def course(y, L, turn, holes=(), back=0):                 # one row, lapping round the corner every other time; back: the end that stops square, against the wall
        e = .02 if turn else -.05; lo, hi = -L / 2 - e * (back >= 0), L / 2 + e * (back <= 0); xs = np.r_[lo, np.arange(lo + bl * (.5 if turn else 1), hi - .06, bl), hi]
        for a, b in zip(xs, xs[1:]):
            bits = [(a, b)]
            for h0, h1 in holes: bits = [q for u, v in bits for q in ((u, min(v, h0)), (max(u, h1), v)) if q[1] - q[0] > .02]
            for q in bits: yield q
    bricks = ['#a8654a', '#96573f', '#b37455', '#8a4d3a']
    def lay(y, a, b, yw, off, d=.07, col=None):
        with m.at(yaw=yw):
            o, q = np.array([(a + b) / 2, y, off - .015 + r.normal(0, .0025)]), np.array([b - a - .010, bh - .010, d]); m.box(q, '#ffffff', STONE, 0, pos=o, solid=False); P = local(m, -1); m.C[-1] = look(P if yw == 0 else P * (0, 1, 0) + (9, 0, 0) + P[..., [2, 1, 0]] * (.4, 0, 1), tint(r.choice(bricks), r, .82, 1.12))
    for k in range(int(H / bh)):
        y = (k + .5) * bh; hole = []
        if y < lh + bh: hole.append((-lw - (.09 if y > lh else 0), lw + (.09 if y > lh else 0)))          # the lintel is let in on top
        if my - .10 < y: g = float(arc(y - bh * .25)); hole += [(-g, g)] if y - bh * .4 < my + sp + mr + .11 else []
        for a, b in course(y, W, k % 2, hole): lay(y, a, b, 0, z)
        for s in (-1, 1): [lay(y, a, b, 90 * s, W / 2) for a, b in course(y, D, 1 - k % 2, back=s)]
    for k in range(int(round((up - H) / bh))):                 # the flue, over the mouth where the smoke is
        y = H + (k + .5) * bh; hw = (.62, .55, .48, .41)[k] if k < 4 else .36; [lay(y, a, b, 0, z - .03) for a, b in course(y, 2 * hw, k % 2)]          # it starts wide and is drawn in, a course at a time
        for s in (-1, 1):
            with m.at((0, 0, z - .28)): [lay(y, a, b, 90 * s, hw) for a, b in course(y, .50, 1 - k % 2, back=s)]
            if k < 4: x0, x1, y1 = hw + .012, (.55, .48, .41, .36)[k] + .018, y + bh / 2 - .006; m.quad((s * x0, y1, z - .024), (s * x0, y1, z - .53), (s * x1, y1 + .030, z - .53), (s * x1, y1 + .030, z - .024), '#a39684', STONE, (s, 1.6, 0), solid=False); m.tris([[(s * x0, y1, z - .024), (s * x1, y1 + .030, z - .024), (s * x1, y1, z - .024)]], [[(0, 0, 1)] * 3], '#a39684', STONE, solid=False); m.box((hw - .05, bh, .47), '#8d8070', STONE, 0, pos=(s * (hw - .03) / 2, y, z - .285), solid=False)
    m.box((.70, up - H, .49), mort, STONE, 0, pos=(0, (H + up) / 2, z - .285), solid=False)
    # mortar behind the bricks, left open where there is a hole
    zf = z - .008; quad = lambda x0, y0, x1, y1: m.quad((x0, y0, zf), (x1, y0, zf), (x1, y1, zf), (x0, y1, zf), mort, STONE, (0, 0, 1), solid=False); w = W / 2 - .01
    for s in (-1, 1): quad(*sorted((s * lw, s * w))[:1], 0, sorted((s * lw, s * w))[1], my - .06); quad(sorted((s * (mw / 2 + .03), s * w))[0], my - .06, sorted((s * (mw / 2 + .03), s * w))[1], H)
    quad(-lw, lh, lw, my - .06); q = np.linspace(-1, 1, 15) * (mw / 2 + .03)
    for a, b in zip(q, q[1:]): ya, yb = (my + sp + (mr + .03) * math.sqrt(max(0, 1 - (e / (mw / 2 + .03)) ** 2)) for e in (a, b)); m.quad((a, ya, zf), (b, yb, zf), (b, H, zf), (a, H, zf), mort, STONE, (0, 0, 1), solid=False); m.C[-1] = look(local(m, -1), rgb(mort))
    for s in (-1, 1): m.quad((s * w, 0, zf), (s * w, 0, -z), (s * w, H, -z), (s * w, H, zf), mort, STONE, (s, 0, 0), solid=False)
    m.quad((-w, 0, -z), (w, 0, -z), (w, H, -z), (-w, H, -z), mort, STONE, (0, 0, -1), solid=False)
    for s in (-1, 1):                                         # its top: tiles bedded in lime, under the foot of the flue
        for i in range(2): m.box((.42 - .01, .035, D + .05), tint('#b98a68', r, .85, 1.08), STONE, .008, pos=(s * (W / 2 + .02 - .21 - i * .42 + .0), H + .010, 0), solid=False, fine=True)
        m.quad((s * .62, H + .028, z - .02), (s * .62, H + .028, z - .60), (s * .345, H + .33, z - .56), (s * .345, H + .33, z - .06), '#cfc2a8', PLASTER, (s, .8, 0), solid=False); m.tris([[(s * .62, H + .028, zz), (s * .345, H + .33, zz + dz), (s * .345, H + .028, zz)] for zz, dz in ((z - .02, -.04), (z - .60, .04))], [[(0, 0, 1)] * 3, [(0, 0, -1)] * 3], '#cfc2a8', PLASTER, solid=False)
    m.box((.60, .035, D + .05), '#b0805f', STONE, .008, pos=(0, H + .010, 0), solid=False, fine=True)
    # the mouth: dressed stones, a throat of fire brick, and the dome going back into the dark
    arch(m, 0, my + sp, mw / 2, mr, 11, .125, z - .10, z + .032, STN, CHALK, r, .014)
    for i in range(len(m.P) - 11, len(m.P)): P = local(m, i); s = np.clip(1.10 - (np.hypot(P[..., 0] / (mw / 2), (P[..., 1] - my - sp) / mr) - 1) / .36, 0, 1) * np.clip(.35 + (P[..., 1] - my) / mr, 0, 1) * (.75 + .5 * noise(P * 11)); m.C[i] = m.C[i] * (1 - .86 * np.clip(s, 0, 1))[..., None]
    for s in (-1, 1): m.box((.125, sp + .004, .135), tint(STN, r), STONE, .012, pos=(s * (mw / 2 + .052), my + sp / 2, z - .036), solid=False, fine=True)
    t = np.linspace(0, 1, 15); sec = lambda gw, gh, y0: np.vstack([[(gw, y0)], np.column_stack([gw * np.cos(t * math.pi), y0 + sp + gh * np.sin(t * math.pi)]), [(-gw, y0)]])
    rings = [(z - .06, mw / 2 - .008, mr - .008, .30), (z - .20, mw / 2 - .02, mr - .015, .15), (z - .33, mw / 2 - .02, mr - .02, .09), (z - .335, mw / 2 + .05, mr + .05, .05), (z - .60, .60, mr + .10, .035), (z - .95, .50, mr + .05, .028), (z - 1.12, .30, mr - .08, .022)]; V = np.stack([np.column_stack([sec(a, b, my), np.full(17, zz)]) for zz, a, b, _ in rings]); sh = np.array([q[3] for q in rings])[:, None, None]
    m.grid(lambda u, v: V, 6, 16, lambda V: rgb('#a8765a') * sh * (.8 + .5 * noise(V * 8))[..., None], STONE, solid=False); point_out(m, (0, my + .12, z - .5)); m.N[-1] = -m.N[-1]
    m.tris([[(0, my + .15, z - 1.12), V[-1][i], V[-1][i + 1]] for i in range(16)], np.tile((0., 0., 1.), (16, 3, 1)), rgb('#a8765a') * .02, PLAIN, solid=False); m.tris([[(0, my + .15, z - 1.12), V[-1][-1], V[-1][0]]], [[(0., 0., 1.)] * 3], rgb('#a8765a') * .02, PLAIN, solid=False)
    m.quad((-.5, my - .05, z - 1.10), (.5, my - .05, z - 1.10), (.5, my + .06, z - 1.10), (-.5, my + .06, z - 1.10), rgb('#a8765a') * .02, PLAIN, (0, 0, 1), solid=False)          # and shut where that meets the floor
    m.grid(lambda u, v: np.stack([(u - .5) * 1.16, my + .002 + 0 * u, z + .02 - v * 1.10], -1), 6, 6, lambda V: rgb('#a3907a') * (.10 + .62 * np.clip((V[..., 2:] - z + .42) / .44, 0, 1)), STONE, solid=False); m.N[-1] = np.abs(m.N[-1])
    m.grid(lambda u, v: (lambda x, d: np.stack([x, my + .004 + np.clip(.075 * (1 - (x / .40) ** 2 - ((d - .56) / .27) ** 2), -.01, 1) + .012 * noise(np.stack([x * 30, d * 30, x * 0], -1)), z - d], -1))((u - .5) * .9, .24 + v * .62), 12, 10, lambda V: rgb('#8f877a') * (.16 + .55 * noise(V * 34))[..., None], PLAIN, solid=False); m.N[-1] = m.N[-1] * np.sign(m.N[-1][..., 1:2] + 1e-9)          # ash, and what was left of the last fire
    for i in range(26):
        a, q = r.uniform(0, TAU), math.sqrt(r.random()); x, d = .33 * q * C(a), .54 + .20 * q * Sn(a); hot = lit and r.random() < .7
        with m.at((x, my + .012 + .075 * max(0, 1 - q * q) + r.uniform(0, .012), z - d), yaw=r.uniform(0, 360), pitch=r.normal(0, 14), roll=r.normal(0, 14)): m.box((r.uniform(.035, .10), r.uniform(.022, .038), r.uniform(.026, .044)), '#ff7a2a' if hot else tint(r.choice(['#1a1716', '#2a2422', '#55302a', '#6f6a64'], p=[.42, .28, .14, .16]), r), GLOW if hot else PLAIN, 0, solid=False)
    m.box((mw + .40, .070, .30), STN, STONE, .014, pos=(0, my - .036, z + .055), fine=True, solid=False); [m.box((.09, .10, .13), STN2, STONE, .016, pos=(s * .50, my - .120, z + .07), taper=1.12, fine=True, solid=False) for s in (-1, 1)]          # the sill you rest the loaves on
    # logs
    zi = z - .62; dk = '#3b2c24'
    for a, b, c_, d, n in (((-lw, 0, zf), (-lw, 0, zi), (-lw, lh, zi), (-lw, lh, zf), (1, 0, 0)), ((lw, 0, zf), (lw, 0, zi), (lw, lh, zi), (lw, lh, zf), (-1, 0, 0)), ((-lw, 0, zi), (lw, 0, zi), (lw, lh, zi), (-lw, lh, zi), (0, 0, 1)), ((-lw, lh, zf), (lw, lh, zf), (lw, lh, zi), (-lw, lh, zi), (0, -1, 0)), ((-lw, .004, zf), (lw, .004, zf), (lw, .004, zi), (-lw, .004, zi), (0, 1, 0))): m.quad(a, b, c_, d, dk, STONE, n, solid=False)
    m.box((2 * lw + .175, bh - .008, .10), OAK, WOOD, .009, pos=(0, lh + bh / 2, z - .025), fine=True, solid=False); y = .0
    for row, n in enumerate((8, 7, 7, 4)):
        for i in range(n):
            q = r.uniform(.052, .066); x = -lw + .075 + (i + .5 * (row % 2)) * (2 * lw - .11) / 8 + r.normal(0, .004); s = r.choice([0, 180, 60, -60])
            with m.at((x, .040 + row * .083 + r.normal(0, .004), z - .055 + r.uniform(-.04, .025)), roll=s + r.normal(0, 14), yaw=r.normal(0, 2.2)): billet(m, r, .42, q * 1.22, r.choice(['#c39a66', '#b98a58', '#a97c50', '#cdaa7c']))
    with m.at((lw - .30, .036, z + .24), yaw=58, roll=70): billet(m, r, .36, .072)
    # irons: the damper in the flue, the hooks
    y = H + .46; m.box((.30, .045, .012), IRONB, METAL, .003, pos=(0, y, z - .004), solid=False, fine=True); m.tube([(.06, y, .0 + z), (.06, y, z + .055), (.13, y, z + .055), (.13, y, z)], .0065, IRONB, METAL, 6, solid=False)
    if wt: [rust(m, x, y - .02, z - .0075, r.uniform(.12, .26), .030, r, '#b3a288') for x in (-.12, .06, .13)]
    with m.at((mw / 2 + .38, my + .42, z + .03)): peel(m, r)
    with m.at((-mw / 2 - .40, my + .36, z + .03)):            # and the rake for the ashes
        m.tube([(0, .02, .045), (0, -.66, .045), (0, -1.12, .045)], [.011, .013, .012], '#9a7a50', WOOD, 8, solid=False); m.tube([(0, -1.05, .045), (0, -1.20, .045)], .015, IRONB, METAL, 8, solid=False); m.box((.19, .085, .007), '#4a4744', METAL, .002, pos=(0, -1.215, .052), solid=False, fine=True); m.tube([(0, .010, -.03), (0, .010, .060), (0, .030, .066)], .0048, IRONB, METAL, 6, solid=False)
    if wt: silt(m, -lw + .01, zf - .25, lw - .01, zf + .02, r, .05, 'lr', 12, .30); silt(m, -mw / 2 + .02, z - .10, .05, z + .19, r, .016, 'l', 10, .36, y=my)

def peel(m, rng, L=1.36):
    """The long shovel for loaves, hung blade down from a hook at the origin: one pale board, thin at the lip, its end scorched."""
    z = .055; m.tube([(0, .06, z), (0, -.10, z), (0, -L * .5, z), (0, -L + .36, z)], [.0125, .0145, .0155, .0165], '#b8925f', WOOD, 9, solid=False); y1, y0, w = -L + .44, -L, .150
    o = [(-.022, y1), (-.034, y1 - .045), (-.105, y1 - .085), (-w, y1 - .125), (-w, y0 + .05), (-w + .012, y0 + .016), (-w + .04, y0), (w - .04, y0), (w - .012, y0 + .016), (w, y0 + .05), (w, y1 - .125), (.105, y1 - .085), (.034, y1 - .045), (.022, y1)]; k = len(o); c = rgb('#d3b283'); th = lambda y: .0035 + .0075 * np.clip((y - y0) / .34, 0, 1)
    burn = lambda P: c * (1 - .72 * np.clip(1 - (P[..., 1:2] - y0) / .055 + .9 * (noise(P * 40)[..., None] - .5), 0, 1)); xs = np.array(o)
    for sg in (1, -1):
        rows = [(p, q) for p, q in zip(o[:k // 2], o[::-1][:k // 2])]; P = []
        for (a, b), (d, e) in zip(rows, rows[1:]): A, B, C_, D_ = ((*p, z + sg * th(p[1])) for p in (a, b, e, d)); P += [[A, B, C_], [A, C_, D_]]
        P = np.array(P); m.tris(P, np.tile((0., 0., float(sg)), (len(P), 3, 1)), '#d3b283', WOOD, solid=False, grain=(P[..., 1], P[..., 0])); m.C[-1] = burn(P) * (.92 + .1 * np.floor((P[:, :1, :1] + .5) * 7 % 2))
    P, N = [], []
    for i in range(k): a, b = o[i], o[(i + 1) % k]; q = [(*a, z + th(a[1])), (*a, z - th(a[1])), (*b, z - th(b[1])), (*b, z + th(b[1]))]; P += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]; N += [[norm(np.array([-(b[1] - a[1]), b[0] - a[0], 0.])) * -1] * 3] * 2
    P = np.array(P); m.tris(P, N, '#d3b283', WOOD, solid=False); m.C[-1] = burn(P) * .85
    m.tube(loop(.017, 9, 'xy', (0, .052, z)), .0028, ROPE, LAID, 5, solid=False); m.tube([(0, .066, -.03), (0, .066, z + .012), (0, .086, z + .022)], .0048, IRONB, METAL, 6, solid=False)

def billet(m, rng, L, r, c='#b98f5e'):
    """Firewood lying along z, its near end at z = 0: a round split in halves or quarters, bark on the outside, its ends checked from the heart outward."""
    g = own(rng); k = rng.choice([2, 4, 4, 3]); n = 6; a = np.linspace(0, TAU / k, n) - math.pi / k + math.pi / 2; w = r * (1 + .07 * rng.normal(0, 1, n)); col = tint(c, rng, .85, 1.12); bark = tint('#4a392b', rng, .8, 1.2)
    n = 5 + 24 // k; b = np.linspace(a[0], a[-1], n); w = np.interp(b, a, w); T_ = .0045 * g.uniform(.7, 1.3); heart = np.array([w.mean() * .55 * (1 if k > 2 else .7)]) * (0, 1); s_ = np.linspace(0, -L, 4); drift = g.normal(0, .002, (4, 2)); burr = g.normal(0, .0016, (4, n)) + .0022 * (-1.) ** np.arange(n)
    o = [np.column_stack([(w + burr[i]) * np.cos(b), (w + burr[i]) * np.sin(b)]) * (1 - .10 * i / 3 * g.uniform(.3, 1)) - heart + drift[i] for i in range(4)]; q = [e * (1 - T_ / r) - heart * T_ / r for e in o]; hub = [-heart + drift[i] for i in range(4)]; at = lambda e, i: np.array([*e, s_[i]])
    P, N, A, B, Cc = [], [], [], [], []; mid = np.column_stack([np.cos(b), np.sin(b), b * 0])
    for i in range(3):
        for j in range(n - 1):
            P += [[at(o[i][j], i), at(o[i][j + 1], i), at(o[i + 1][j + 1], i + 1)], [at(o[i][j], i), at(o[i + 1][j + 1], i + 1), at(o[i + 1][j], i + 1)]]; N += [[mid[j], mid[j + 1], mid[j + 1]], [mid[j], mid[j + 1], mid[j]]]
            A += [[s_[i], s_[i], s_[i + 1]], [s_[i], s_[i + 1], s_[i + 1]]]; B += [[b[j], b[j + 1], b[j + 1]], [b[j], b[j + 1], b[j]]]; Cc += [[np.array([.72, 1.18, 1.18])[[j % 2, 1 - j % 2, 1 - j % 2]]], [np.array([.72, 1.18, 1.18])[[j % 2, 1 - j % 2, j % 2]]]]
    m.tris(np.array(P), N, bark * np.array(Cc).reshape(-1, 3, 1), DEAD, solid=False, grain=(np.array(A), np.array(B) * r))
    for j, sg in ((0, 1), (n - 1, -1)):                          # where the axe went through, a little hollow and never flat
        P, N, A, B = [], [], [], []; belly = [0, *g.normal(0, .0026, 2), 0]
        for i in range(3):
            h0, h1, e0, e1 = at(hub[i], i), at(hub[i + 1], i + 1), at(o[i][j], i), at(o[i + 1][j], i + 1); u = norm(e0 - h0); nn = np.array([u[1], -u[0], 0]) * sg; f0, f1 = (h0 + e0) / 2 + (nn[0] * belly[i], nn[1] * belly[i], 0), (h1 + e1) / 2 + (nn[0] * belly[i + 1], nn[1] * belly[i + 1], 0)
            for p0, p1, p2, p3, t0, t1 in ((h0, f0, f1, h1, 0, .5), (f0, e0, e1, f1, .5, 1)):
                fc = norm(np.cross(p1 - p0, p2 - p0)); fc = fc if fc @ nn > 0 else -fc; P += [[p0, p1, p2], [p0, p2, p3]]; N += [[fc] * 3] * 2; A += [[p0[2], p1[2], p2[2]], [p0[2], p2[2], p3[2]]]; B += [[t0, t1, t1], [t0, t1, t0]]
        m.tris(np.array(P), N, col * g.uniform(.86, 1.06), WOOD, solid=False, grain=(np.array(A), np.array(B) * r))
    for i, sg in ((0, 1), (3, -1)):
        nn = [(0, 0, sg)] * 3; h = at(hub[i], i); f = [[h, at(q[i][j], i), at(q[i][j + 1], i)] for j in range(n - 1)]; P = np.array(f); m.tris(P, [nn] * len(P), col * 1.28, WOOD, solid=False, grain=(1001 + P[..., 0] - h[0], P[..., 1] - h[1]))
        P = np.array([t for j in range(n - 1) for t in ([at(q[i][j], i), at(o[i][j], i), at(o[i][j + 1], i)], [at(q[i][j], i), at(o[i][j + 1], i), at(q[i][j + 1], i)])]); m.tris(P, [nn] * len(P), bark * .9, PLAIN, solid=False)
        P = []
        for t in g.uniform(b[0] + .15, b[-1] - .15, int(g.integers(1, 4))): d = np.array([math.cos(t), math.sin(t), 0]); e = np.array([-d[1], d[0], 0]) * g.uniform(.0005, .0011); l0, l1 = r * g.uniform(.12, .3), r * g.uniform(.6, .88); P.append([h + d * l0, h + d * l1 + e, h + d * l1 - e])
        m.tris(np.array(P) + (0, 0, sg * .0015), [nn] * len(P), col * .22, PLAIN, solid=False)

def bread_rack(m, rng, W=1.1, H=1.7):
    """A slatted rack to cool the loaves on, pegged and wedged like the rest of his furniture, a floured cloth over one of its shelves."""
    r = own(rng); wt = wet(m); j0 = len(m.P); Y = (.30, .72, 1.14, 1.56); X = W / 2 - .0225; c = lambda a=.90, b=1.06: tint('#b8925f', r, a, b)
    for s in (-1, 1):
        for z in (-.18, .18):                                 # square where a rail goes through, its corners taken off between
            k = c(); cuts = [0, *[y - .030 + e for y in Y for e in (-.055, .055)], H]
            for i, (a, b) in enumerate(zip(cuts, cuts[1:])): m.box((.045, b - a, .045), k, WOOD, .0125 if i % 2 == 0 else .0022, pos=(s * X, (a + b) / 2, z), fine=True, solid=False)
            with m.at((s * X, 0, z)): m.lathe([(.0215, H - .001), (.020, H + .008), (.012, H + .015), (0, H + .017)], k, WOOD, 14, solid=False)
        for y in Y:
            m.box((.024, .048, .435), c(), WOOD, .004, pos=(s * X, y - .030, 0), fine=True, solid=False)          # right through, and a wedge either side of the peg
            for z in (-1, 1): m.box((.006, .052, .0035), WALNUT, WOOD, 0, pos=(s * X, y - .030, z * .2178), solid=False); nail(m, (s * (X + .0230), y - .030, z * .18), 0, s, .0050, WALNUT, WOOD)
    m.box((W, H, .42), WOODC, WOOD, pos=(0, H / 2, 0)); drop(m)
    for a, b in ((-1, 1), (1, -1)): beam(m, (a * (W / 2 - .03), .34, -.209 - .005 * a), (b * (W / 2 - .03), 1.50, -.209 - .005 * a), .032, .009, '#a8834f', bevel=.002)          # braced behind
    gone = (int(r.integers(4)), 4); xs = np.linspace(-.17, .17, 6)
    for k, y in enumerate(Y):
        for i, z in enumerate(xs):
            if (k, i) == gone and k != 2: continue           # one has gone, one has sprung
            with m.at((0, y + (.012 if (k, i) == (1, 1) else 0), z), roll=1.3 if (k, i) == (1, 1) else 0): m.box((W - .012, .015, .046), tint(PINE, r, .82, 1.06), WOOD, .0032, solid=False, fine=True)
        if k == 2:                                             # the cloth lies down between them
            def f(u, v):
                x = (u - .5) * .74 + .04; L = .575 + .11 * np.clip((u - .72) / .28, 0, 1) ** 1.5 + .02 * np.sin(u * 5); d = v * L; lap = np.clip(d - .400, 0, 9); h = .0150 - .0050 * np.clip(np.cos((d - .187) / .068 * TAU), 0, 1) * (d < .37) + .0018 * np.sin(x * 38) * (d < .4); q = np.clip(lap / .016, 0, math.pi / 2)
                return np.stack([x + .012 * np.sin(d * 9), y + h - .010 * (1 - np.cos(q)) - np.clip(lap - .0251, 0, 9), np.where(d < .400, -.187 + d, .213 + .010 * np.sin(q)) + (.014 * np.sin(x * 23 + 1) + .008 * np.sin(x * 41)) * np.clip(lap / .14, 0, 1) + .010 * np.clip(lap / .14, 0, 1)], -1)
            m.grid(f, 40, 34, lambda V: rgb('#e4dac4') * (.84 + .22 * noise(V * 14) - .10 * np.exp(-(((V[..., 0] - .04 + .37) % .74 - .012) / .006) ** 2))[..., None], CLOTH, True, solid=False)
            u = np.linspace(0, 1, 41); m.tube(f(u, np.ones(41)), .0024, '#d6cbb2', CLOTH, 5, solid=False)          # its hem
        x = -W / 2 + .20
        while x < W / 2 - .16 and y > .4:
            lg = r.random() < .35
            if r.random() < .75 and not wt:
                with m.at((x, y + (.0135 if k == 2 else .009), r.uniform(-.03, .03)), yaw=90 + r.normal(0, 8) if not lg else r.normal(0, 5)): loaf(m, r, long=lg)
            x += .26 if not lg else .36
    if wt: stood(m, j0, r.uniform(.07, .10))

def candlestick(m, rng, h=.62):
    turned(m, [(0, 0), (.094, 0), (.100, .004), (.100, .012), (.092, .017), (.074, .024), (.050, .040), (.034, .062), (.028, .078), (.036, .084), (.040, .094), (.036, .104), (.025, .110), (.021, .135), (.030, .170), (.033, .205), (.027, .260), (.0185, h - .20), (.0165, h - .165), (.024, h - .158), (.028, h - .146), (.024, h - .134), (.0165, h - .127), (.0155, h - .075), (.020, h - .055), (.034, h - .034), (.054, h - .020), (.066, h - .010), (.0675, h - .004), (.063, h - .001), (.042, h - .010), (.024, h - .012), (.023, h + .020), (.0255, h + .024), (.0215, h + .026)], BRASS, 30, METAL, False, 34)
    wax(m, .0205, h - .01, h + .20, rng, 7)

def chandelier(m, rng, r=.75):
    """An iron ring of candles on three chains from the origin."""
    m.lathe([(r - .014, -1.64), (r + .014, -1.64), (r + .014, -1.54), (r - .014, -1.54), (r - .014, -1.64)], IRONB, METAL, 36, solid=False); m.tube([(0, 0, 0), (0, -.9, 0)], .012, IRONB, METAL, 6, solid=False)
    for y in (-1.645, -1.535): loop_ = [(r * C(a), y, r * Sn(a)) for a in np.linspace(0, TAU, 37)]; m.tube(loop_, .014, IRONB, METAL, 6, solid=False)
    for i in range(3):
        a = i * TAU / 3; d = norm(np.array([r * C(a), -.64, r * Sn(a)])); A, B = np.array([0, -.9, 0]), np.array([r * C(a), -1.526, r * Sn(a)]); w = np.array([-Sn(a), 0, C(a)]); n_ = np.cross(d, w); hoop = lambda o, e: m.tube([o + .0125 * (C(q) * d + Sn(q) * e) for q in np.linspace(0, TAU, 15)], .0040, IRONB, METAL, 6, solid=False)
        for o, s in ((A, 1), (B, -1)): hoop(o + s * d * (.050 if s > 0 else .014), w); hoop(o + s * d * (.0665 if s > 0 else .0305), n_)          # eye in eye at either end, or it couldn't hang true
        m.tube([A + d * .080, B - d * .044], .009, IRONB, METAL, 8, solid=False); m.tube([(0, -1.59, 0), (r * C(a), -1.59, r * Sn(a))], .012, IRONB, METAL, 6, solid=False)
    m.ball(.05, IRONB, METAL, pos=(0, -1.59, 0), seg=10, rings=6, solid=False); m.ball(.04, IRONB, METAL, pos=(0, -.9, 0), seg=10, rings=6, solid=False)
    for i in range(12):
        a = (i + .5) * TAU / 12; k = rng.uniform(.06, .19)
        with m.at((r * C(a), -1.53, r * Sn(a))):
            m.lathe([(.012, 0), (.030, .012), (.062, .020), (.066, .036), (.050, .028), (0, .026)], IRONB, METAL, 12, solid=False)
            if rng.random() < .85: m.lathe([(.030, .026), (.024, .040), (.021, k), (.012, k + .010), (0, k + .004)], '#e8dcc0', PLAIN, 9, solid=False); m.tube([(0, k, 0), (.003, k + .028, 0)], .0025, '#2a2019', PLAIN, 4, solid=False)


def lectern(m, rng):
    """An oak reading desk, read from the +z side, and the big book left open on it: wetted, dried in waves, a ribbon in it."""
    r = own(rng); c = tint(OAK, r, .80, .95); o = dict(solid=False)
    for a in (45, 135):                                      # two sledge feet, halved together, stepping down to a pad at each end
        with m.at((0, 0, 0), yaw=a):
            m.box((.30, .060, .072), c * .9, WOOD, .010, pos=(0, .056, 0), fine=True, **o); m.box((.56, .034, .070), c * .9, WOOD, .009, pos=(0, .030, 0), fine=True, **o)
            for s in (-1, 1): m.box((.085, .016, .084), c * .8, WOOD, .005, pos=(s * .245, .008, 0), fine=True, **o)
    turned(m, [(.062, .085), (.066, .10), (.060, .115), (.044, .125), (.040, .15), (.046, .30), (.049, .46), (.043, .62), (.034, .80), (.031, .92), (.036, .935), (.050, .945), (.054, .965), (.050, .985), (.036, .995), (.034, 1.012), (.040, 1.030), (.056, 1.052), (.066, 1.066), (.070, 1.076), (.070, 1.084)], c, 24)
    m.lathe([(.05, .0), (.05, 1.1)], c, WOOD, 8); drop(m)
    m.box((.156, .018, .156), c * .92, WOOD, .005, pos=(0, 1.091, 0), fine=True, **o)          # a square cap, and on it a bracket sawn to the slope, that the desk is screwed down to
    under = lambda z: 1.155 - .0125 / C(math.radians(26)) - z * math.tan(math.radians(26)); L = np.concatenate([curve([(-.168, under(-.168) - .014, 0), (-.158, 1.1880, 0), (-.132, 1.1640, 0), (-.104, 1.1480, 0), (-.086, 1.1260, 0), (-.078, 1.0995, 0)], 4)[:, :2], [(-.02, 1.0995), (.066, 1.0995)]]); T = np.column_stack([L[:, 0], under(L[:, 0])])
    for s in (-1, 1): h_ = s * .043; A, B = (np.column_stack([q[:, 0] * 0 + h_, q[:, 1], q[:, 0]]) for q in (L, T)); F = np.concatenate([np.stack([A[:-1], A[1:], B[1:]], 1), np.stack([A[:-1], B[1:], B[:-1]], 1)]); m.tris(F, np.tile((float(s), 0., 0.), (len(F), 3, 1)), c * .86, WOOD, grain=(F[..., 2], F[..., 1] * 1.), **o)
    E = np.concatenate([[T[0]], L, [T[-1]]]); G = np.stack([np.column_stack([E[:, 0] * 0 + s * .043, E[:, 1], E[:, 0]]) for s in (-1, 1)]); skin(m, G, c * .82, WOOD, 35); q = m.P[-1].mean(1) - m.point((0, 1.17, -.03)); f = (m.N[-1].mean(1) * q).sum(1); m.N[-1] = m.N[-1] * np.sign(np.median(f))
    with m.at((0, 1.155, 0), pitch=26):
        plank(m, (.60, .024, .46), c, (0, 0, 0), r, .005); W, D = .60, .46
        for s in (-1, 1): m.box((.030, .050, D + .012), c * .86, WOOD, .006, pos=(s * (W / 2 + .006), -.008, 0), fine=True, **o)
        m.box((W + .07, .056, .026), c * .86, WOOD, .008, pos=(0, .012, D / 2 + .006), fine=True, **o); m.box((W + .02, .040, .022), c * .86, WOOD, .006, pos=(0, -.010, -D / 2), fine=True, **o)
        for s in (-1, 1): m.box((.040, .022, .36), c * .84, WOOD, .005, pos=(s * .200, -.022, 0), fine=True, **o)          # battens across the boards
        w, d, y0 = .205, .300, .013; a = r.uniform(0, 9); rise = lambda u: .034 * np.clip(1 - u, 0, 1) ** .35 * np.clip(u * 9, 0, 1) ** .6 + .004          # how the leaves lie, from the gutter out
        m.box((.440, .007, .322), '#5a2f26', CLOTH, .003, pos=(0, y0 + .0035, .02), fine=True, **o)
        for s in (-1, 1):
            T = lambda u, v, s=s: np.stack([s * u * w, y0 + .007 + rise(u) + .0035 * np.sin(v * 13 + u * 5 + a + s) * u ** 2, (v - .5) * d + .02], -1)          # it dried in waves
            m.grid(lambda u, v, s=s: T(u if s > 0 else 1 - u, 1 - v), 14, 14, lambda V: rgb('#e4d8bb') * (.84 + .20 * fbm(V * 9 + a, 2))[..., None] * np.where(np.abs(V[..., :1] * 0 + 1) > 0, 1, 1), PLAIN, True, **o)
            for z in (0, 1): m.grid(lambda u, v, s=s, z=z: (lambda q: np.stack([q[..., 0], y0 + .007 + (q[..., 1] - y0 - .007) * v, q[..., 2]], -1))(T(u, u * 0 + z)), 12, 3, lambda V: rgb('#c9b890') * (.72 + .42 * noise(V * (3, 900, 3)))[..., None], PLAIN, True, **o)          # the cut edges of the leaves
            m.grid(lambda u, v, s=s: (lambda q: np.stack([q[..., 0], y0 + .007 + (q[..., 1] - y0 - .007) * v, q[..., 2]], -1))(T(u * 0 + 1, u)), 12, 2, '#b8a67e', PLAIN, True, **o)
            for col in (0, 1):                               # two columns of print, a red initial, a chapter ending short
                x0 = .17 + col * .40; x1 = x0 + .34; nod = np.arange(15) / 14; Q = lambda x: x if s > 0 else 1.08 - x
                def on(u, v): a_, b_ = np.minimum(np.floor(u * 14), 13), np.minimum(np.floor(v * 14), 13); f, g_ = (u * 14 - a_)[:, None], (v * 14 - b_)[:, None]; t_ = lambda i, j: T((a_ + i) / 14, (b_ + j) / 14); return (t_(0, 0) * (1 - f) + t_(1, 0) * f) * (1 - g_) + (t_(0, 1) * (1 - f) + t_(1, 1) * f) * g_          # on the sheet as it was drawn, facet for facet
                for i in range(22):
                    v = .08 + i * .038; short = (i == 12 and col == 0) or (i == 13); b = x0 + (x1 - x0) * (r.uniform(.25, .6) if short else 1); a0 = x0 + ((x1 - x0) * .24 if i < 3 and col == 0 else 0)
                    if i == 13: continue
                    lo, hi = sorted((Q(a0), Q(b))); q = np.concatenate([[lo], nod[(nod > lo + .004) & (nod < hi - .004)], [hi]]); n_ = len(q) - 1; e = np.stack([on(q, q * 0 + v), on(q, q * 0 + v + .015)]) + (0, .0014, 0)
                    P = np.array([[e[0, k], e[1, k], e[1, k + 1]] for k in range(n_)] + [[e[0, k], e[1, k + 1], e[0, k + 1]] for k in range(n_)]); P = P if s > 0 else P[:, ::-1]; m.tris(P, np.tile((0., 1., 0.), (2 * n_, 3, 1)), '#8d8069', PLAIN, **o)
                if col == 0: q0, q1 = sorted((Q(x0), Q(x0 + .065))); A = on(np.array([q0, q1, q1, q0]), np.array([.08, .08, .18, .18])) + (0, .0020, 0); m.quad(*(A[k] for k in ((3, 2, 1, 0) if s > 0 else (0, 1, 2, 3))), '#a8433a', PLAIN, (0, 1, 0), **o)
        m.box((.030, .024, .298), '#b8a67e', CLOTH, .002, pos=(0, y0 + .018, .02), fine=True, **o)          # the back of the sewn sheets, down in the gutter
        dn = np.array([0, -C(math.radians(26)), Sn(math.radians(26))]); lip = np.array([.030, .0425, D / 2 + .0195]); hang = [lip + dn * d + (.006 * math.sin(d * 24), 0, .0040 * math.sin(d * 31)) for d in (.012, .045, .085, .125, .165)]          # the ribbon: down the gutter, over the ledge, and then it simply hangs
        rb = [(.002, y0 + .032, -.115), (.004, y0 + .0325, .0), (.010, y0 + .0335, .110), (.013, y0 + .0330, .166), (.018, y0 + .0215, .182), (.022, .0290, .198), (.026, .0420, .222), tuple(lip - (0, .0004, .006))]
        strap(m, rb + [tuple(h) for h in hang], .0125, (1, 0, 0), lambda V: rgb('#a23a33') * (.80 + .45 * noise(V * 40))[..., None], .0016, CLOTH, 4)
def font(m, rng):
    """Eight-sided and carved: a stepped foot, a clustered stem, a panelled bowl lined with lead."""
    f8 = math.cos(math.pi / 8)
    m.lathe([(.38, 0), (.38, 1.02), (0, 1.02)], STN, STONE, 8); drop(m)
    for r, y0, y1, c in ((.47, 0, .10, STN2), (.38, .10, .19, STN)): m.lathe([(0, y0), (r, y0), (r, y1 - .018), (r - .018, y1), (0, y1)], tint(c, rng), STONE, 8, crease=25, solid=False)
    m.lathe([(.27, .19), (.27, .215), (.235, .235), (.215, .26), (.225, .275), (.20, .295), (.155, .31), (.155, .60), (.19, .615), (.215, .635), (.205, .655), (.25, .70), (.325, .755), (.350, .775), (.350, .795)], STN, STONE, 24, crease=35, solid=False)
    for k in range(8):
        with m.at(yaw=k * 45):                               # shafts round the stem
            with m.at((0, 0, .165)): m.lathe([(.040, .29), (.040, .305), (.030, .315), (.027, .33), (.027, .575), (.032, .585), (.042, .605), (.042, .62)], tint(STN, rng, .9, 1.08), STONE, 10, solid=False)
        with m.at(yaw=k * 45 + 22.5):                        # the bowl, side by side
            R = .385 * f8; w = 2 * .385 * math.sin(math.pi / 8); c = tint(STN, rng, .90, 1.08); m.grid(lambda u, v, w=w, R=R: np.stack([(u - .5) * w * .98, .80 + v * .19, 0 * u + R - .022], -1), 6, 5, c * .82, STONE, solid=False)
            for y0, y1 in ((.785, .812), (.975, 1.02)): m.box((w + .005, y1 - y0, .05), c, STONE, .007, pos=(0, (y0 + y1) / 2, R - .02), solid=False, fine=True)
            for x in (-1, 1): m.box((.030, .20, .045), c, STONE, .007, pos=(x * (w / 2 - .010), .89, R - .022), solid=False, fine=True)
            if k % 2:                                        # a ring of four lobes; and a fish between
                for q in range(4): m.tube(loop(.031, 13, 'xy', (.036 * C(q * TAU / 4 + TAU / 8), .893 + .036 * Sn(q * TAU / 4 + TAU / 8), R - .019)), .0085, c, STONE, 6, solid=False)
                m.ball(.015, c, STONE, (0, .893, R - .018), .9, 8, 5, solid=False)
            else:
                t = np.linspace(0, TAU, 25); u = np.stack([.074 * np.cos(t) - .006, .893 + .040 * np.sin(t) * (1 + .15 * np.cos(t)), 0 * t + R - .021], 1); g = -1 if k % 4 else 1; u[:, 0] *= g
                def body(a_, b_, g=g): q = a_ * TAU; r = np.sin(b_ * math.pi / 2); return np.stack([g * (.074 * np.cos(q) * r - .006), .893 + .034 * np.sin(q) * (1 + .2 * np.cos(q)) * r, R - .022 + .020 * np.cos(b_ * math.pi / 2)], -1)
                m.grid((lambda a_, b_: body(a_, 1 - b_)) if g > 0 else body, 18, 5, c, STONE, solid=False)
                for sg in (-1, 1): m.tris([[(g * -.066, .893, R - .006), (g * -.108, .893 + sg * .034, R - .012), (g * -.094, .893, R - .008)]], [[(0, 0, 1)] * 3], c, STONE, 0.0, False)
                m.ball(.0055, c * .4, STONE, (g * .044, .902, R - .008), .8, 6, 4, solid=False); m.tube([(g * .026, .918, R - .008), (g * .020, .893, R - .003), (g * .026, .868, R - .008)], .003, c * .7, STONE, 5, solid=False)
    m.lathe([(.385, 1.018), (.385, 1.022), (.31, 1.022), (.30, 1.010)], STN, STONE, 8, crease=25, solid=False, flip=False); m.lathe([(.312, 1.024), (.300, 1.026), (.285, .96), (.20, .875), (0, .855)], '#6f7780', METAL, 28, solid=False, flip=False); m.lathe([(.292, .972), (0, .972)], '#1d3a40', GLASS, 28, solid=False)

def millstones(m, rng):
    """A pair of burr stones in their tun: the bed stone boxed in staves, the runner pieced from blocks and hooped, and a spout for the meal."""
    TAU = 2 * math.pi
    m.lathe([(0, 0), (1.12, 0), (1.12, .545), (0, .545)], tint(STN, rng, .7, .75), STONE, 40)                                      # the bed stone, mostly hidden
    n = 34
    for k in range(n):                                       # the tun: staves stood on end about it
        with m.at(yaw=k * 360 / n + rng.normal(0, .12)): h = .60 + rng.normal(0, .004); m.box((2 * 1.215 * math.tan(math.pi / n) - .005, h, .045), tint(WOODL, rng, .78, 1.06), WOOD, .007, pos=(0, h / 2, 1.215 + rng.normal(0, .002)), solid=False, fine=True)
    m.lathe([(1.10, .575), (1.195, .575)][::-1], '#6f6450', STONE, 48, solid=False, flip=False)                                       # the lake's silt, where the meal went
    for y0, y1 in ((.085, .135), (.455, .505)): m.lathe([(1.235, y0), (1.246, y0 + .003), (1.246, y1 - .003), (1.235, y1)], IRONB, METAL, 68, solid=False)
    # the runner
    m.lathe([(0, .58), (1.07, .58), (1.07, .895), (.34, .895), (.34, .60)], tint(STN, rng, .60, .64), STONE, 40, solid=True)         # the plaster it's set in
    for r0, r1, k in ((.335, .60, 7), (.606, 1.085, 13)):
        off = rng.uniform(0, 6)
        for i in range(k):
            a0, a1 = off + (i + rng.uniform(-.10, .10)) * TAU / k, off + (i + 1 + rng.uniform(-.0, .0)) * TAU / k; g = .0065; c = tint(STN, rng, .84, 1.12) * (1, rng.uniform(.95, 1.0), rng.uniform(.86, 1.0)); w = rng.uniform(0, 40)
            a0 = off + i * TAU / k
            def top(u, v, a0=a0, a1=a1, w=w):
                r = r0 + g + v * (r1 - r0 - 2 * g); a = a0 + g / r + u * (a1 - a0 - 2 * g / r); e = np.minimum(np.minimum(u, 1 - u) * (a1 - a0) * r, np.minimum(v, 1 - v) * (r1 - r0)); P = np.stack([r * np.cos(-a), .903 - .012 * np.exp(-e / .010), r * np.sin(-a)], -1); P[..., 1] += .004 * (noise(P * (9, 1, 9) + w) - .5); return P
            m.grid(lambda u, v: top(1 - u, v), 10, 7, c, STONE, solid=False)
            if r1 > 1:
                def side(u, v, a0=a0, a1=a1, w=w):
                    r = r1 - g; a = a0 + g / r + u * (a1 - a0 - 2 * g / r); y = .892 - v * .305; e = np.minimum(np.minimum(u, 1 - u) * (a1 - a0) * r, np.minimum(v, 1 - v) * .305); r = r + .006 - .012 * np.exp(-e / .010); P = np.stack([r * np.cos(-a), y, r * np.sin(-a)], -1); return P
                m.grid(lambda u, v: side(1 - u, v), 10, 5, c * .97, STONE, solid=False)
    for y0, y1 in ((.640, .690), (.800, .850)):
        m.lathe([(1.080, y0), (1.099, y0 + .003), (1.099, y1 - .003), (1.080, y1)], IRONB, METAL, 64, solid=False)
        for a in (.4, 3.5):                                  # where the hoop was closed, hot
            with m.at(yaw=math.degrees(a)): m.box((.14, y1 - y0 - .006, .010), IRONL, METAL, .003, pos=(0, (y0 + y1) / 2, 1.101), solid=False, fine=True); [m.ball(.009, IRONB, METAL, (x, (y0 + y1) / 2, 1.107), .6, 7, 4, solid=False) for x in (-.045, .045)]
    for q in (0, 90):                                       # the rynd that carries it, across the eye
        with m.at(yaw=q + 20): m.box((.72, .030, .055), IRONL, METAL, .006, pos=(0, .870, 0), solid=False, fine=True)
    m.lathe([(.130, .84), (.175, .84), (.175, .925), (.130, .935)], IRONB, METAL, 20, solid=False)
    with m.at(yaw=38):                                      # the meal spout
        for x in (-.105, .105): beam(m, (x, .545, 1.20), (x, .335, 1.60), .020, .13, WOODC, rng)
        beam(m, (0, .490, 1.20), (0, .280, 1.60), .20, .018, WOODL, rng);

def hopper(m, rng, horse=False):
    """Over the stones: a square funnel on a frame, a slide to close it, and the shoe that shook the grain out. On its horse, which stands astride a pair of stones: the origin is then their middle."""
    if horse:
        for s in (-1, 1):
            beam(m, (-1.42, .985, s * .54), (1.38, .985, s * .54), .09, .09, OAK, rng)
            for x in (-1.36, 1.32): beam(m, (x, 0, s * .54), (x, .940, s * .54), .09, .09, OAK, rng)
        for x in (-1.36,): beam(m, (x, .30, -.54), (x, .30, .54), .05, .09, OAK, rng)
        with m.at((-.76, 1.030, 0), yaw=90): hopper(m, rng)
        return
    j0 = len(m.P); g = own(rng); fr = OAK; bd = PINE; o = dict(solid=False)
    for sx in (-1, 1):
        for sz in (-1, 1): beam(m, (sx * .546, 0, sz * .546), (sx * .496, 1.068, sz * .496), .07, .07, fr, rng)
    for s in (-1, 1): beam(m, (-.505, .34, s * .530), (.505, .34, s * .530), .05, .07, fr, rng); beam(m, (s * .530, .34, -.505), (s * .530, .34, .505), .05, .07, fr, rng)
    for s in (-1, 1): beam(m, (-.485, 1.028, s * .4870), (.485, 1.028, s * .4870), .055, .08, fr, rng); beam(m, (s * .4870, 1.028, -.485), (s * .4870, 1.028, .485), .055, .08, fr, rng)          # it hangs by its shoulders
    a, b, th = .50, .09, .024; ln = math.hypot(a - b, .72); fl = math.degrees(math.atan2(a - b, .72)); H = lambda u: b + (a - b) * u; Yu = lambda u: .42 + .72 * u; N_ = np.array([0, -(a - b), .72]) / ln
    for k in range(4):
        with m.at(yaw=k * 90):
            for j in range(4):                               # four boards a side, mitred at the corners, a bead run along each joint
                u0, u1 = j / 4, (j + 1) / 4; c = tint(bd, rng, .8, 1.1); e = .0045 / .72; q0, q1 = u0 + e * (j > 0), u1 - e * (j < 3); O_ = lambda u, d=0.0: (H(u) - d, Yu(u), H(u) - d); X = lambda p: (-p[0], p[1], p[2])
                m.quad(X(O_(q0)), O_(q0), O_(q1), X(O_(q1)), c, WOOD, n=N_, **o); m.quad(O_(u0, th), X(O_(u0, th)), X(O_(u1, th)), O_(u1, th), c * .8, WOOD, n=-N_, **o)
                if j < 3: v = u1 + e; m.quad(X(O_(q1)), O_(q1), O_(u1, .005), X(O_(u1, .005)), c * .34, PLAIN, n=N_, **o); m.quad(X(O_(u1, .005)), O_(u1, .005), O_(v), X(O_(v)), c * .34, PLAIN, n=N_, **o)
                for s in (-1, 1):
                    for w in (.3, .7):
                        u = u0 + (u1 - u0) * w
                        if abs(Yu(u) - 1.028) < .06 or H(u) < .13: continue
                        with m.at((s * (H(u) - .062), Yu(u), H(u) + .0004), pitch=90 + fl): m.lathe([(.0055, -.001), (.0045, .0018), (0, .0024)], IRONB, METAL, 6, **o)
            for u, n_ in ((0, (0, -1, 0)), (1, (0, 1, 0))): h_, y_ = H(u), Yu(u); m.quad((-h_, y_, h_), (h_, y_, h_), (h_ - th, y_, h_ - th), (-h_ + th, y_, h_ - th), bd, WOOD, n=n_, **o)
            # an angle iron folded down the corner, nailed through both sides
            w, t = .034, .0035; ring = lambda u: [np.array([H(u) + x, Yu(u), H(u) + z]) for x, z in ((-w - .002, -.001), (-w, t), (t, t), (t, -w), (-.001, -w - .002))]; A, B = ring(.045), ring(.985)
            for i, n_ in enumerate(((-.7, 0, .7), N_, (N_[2], N_[1], 0), (.7, 0, -.7))): m.quad(A[i], A[i + 1], B[i + 1], B[i], IRONL, METAL, n=n_, **o)
            m.tris([[A[0], A[2], A[1]], [A[0], A[4], A[2]], [A[4], A[3], A[2]]], np.tile((0., -1., 0.), (3, 3, 1)), IRONL, METAL, **o)
            for u in (.12, .30, .50, .70):
                for x, z, r_ in ((-w / 2, t, dict(pitch=90 + fl)), ):
                    with m.at((H(u) + x, Yu(u), H(u) + z), **r_): m.lathe([(.0060, -.0005), (.0050, .0022), (0, .0030)], IRONB, METAL, 6, **o)
                with m.at((H(u) + t, Yu(u), H(u) - w / 2), yaw=90):
                    with m.at(pitch=90 + fl): m.lathe([(.0060, -.0005), (.0050, .0022), (0, .0030)], IRONB, METAL, 6, **o)
            L = a + .0175 if k % 2 == 0 else a - .0177; m.box((2 * L, .05, .035), tint(fr, g, .92, 1.06), WOOD, .005, pos=(0, 1.15, a), fine=True, **o)          # the rim, two sides housed between the other two
            if k % 2 == 0: [nail(m, (s * a, 1.15 + y, a + .0175), 2, 1, .006) for s in (-1, 1) for y in (-.011, .011)]
            m.box((.230 if k % 2 == 0 else .186, .044, .022), fr, WOOD, .004, pos=(0, .424, .104), fine=True, **o)          # a collar round the mouth
    for s in (-1, 1): m.box((.020, .030, .36), fr, WOOD, .004, pos=(s * .105, .387, .070), fine=True, **o)          # runners
    m.box((.188, .013, .34), bd, WOOD, .003, pos=(0, .3935, .085), fine=True, **o); m.box((.075, .034, .020), fr, WOOD, .004, pos=(0, .398, .262), fine=True, **o)          # the slide, pulled a little way
    tilt = 9; sh = np.array([0, .275, .21]); on = lambda x, y, z: sh + (x, y * C(math.radians(tilt)) - z * Sn(math.radians(tilt)), y * Sn(math.radians(tilt)) + z * C(math.radians(tilt)))
    with m.at(sh, pitch=tilt):                               # the shoe: a tray slung underneath
        m.box((.212, .012, .52), bd, WOOD, .002, **o); [m.box((.014, .068, .52), bd, WOOD, .003, pos=(s * .113, .028, 0), fine=True, **o) for s in (-1, 1)]; m.box((.212, .068, .014), bd, WOOD, .003, pos=(0, .028, -.253), fine=True, **o)
        for s in (-1, 1):
            for z in (-.225, .225): m.tube([(s * .108, .040, z), (s * .127, .040, z)], .0085, ROPE, LAID, 6, **o); m.ball(.0105, ROPE, LAID, (s * .1285, .036, z), 1.1, 8, 5, **o)          # a knot where each rope comes through
    for s in (-1, 1):                                        # slung from the top rails, all four clear of the hopper
        for p, q, ax in ((on(s * .124, .040, .225), np.array([s * .235, 0, .4870]), 0), (on(s * .124, .040, -.225), np.array([s * .4870, 0, -.215]), 2)):
            top = q + (0, .986, 0); mid = (p + top) / 2 - (0, .010, 0); m.tube(curve([p, mid, top], 4), .0045, ROPE, LAID, 6, **o); w = np.array([(-.0325, -.0435), (.0325, -.0435), (.0325, .0435), (-.0325, .0435), (-.0325, -.0435)])
            m.tube([q + ((x if ax else 0) + 0, 1.028 + y, 0 if ax else x) for x, y in w], .0045, ROPE, LAID, 6, **o); m.ball(.0100, ROPE, LAID, tuple(q + (0, .9845, 0)), 1, 8, 5, **o)
    u = .69; M = (0, Yu(u), H(u) + .0022 / N_[2])             # painted on the side it was filled from
    with m.at(M, pitch=fl): lettered(m, 'BARLEY', 0, -.035, .070, lambda V: mix('#3a5f73', bd, .35 * noise(V * 60)[..., None]), 0, .16)
    silt_ = lambda x, z: .735 + .020 * fbm(np.stack([x * 7, 0 * x, z * 7], -1) + 3, 3) - .022 * np.exp(-((x - .05) ** 2 + (z + .04) ** 2) / .012)          # no grain now: what the lake left, dished where it drained
    m.grid(lambda u, v: np.stack([(u - .5) * .508, silt_((u - .5) * .508, (.5 - v) * .508), (.5 - v) * .508], -1), 14, 14, lambda V: rgb('#8f836a') * (.62 + .60 * fbm(V * 12, 3))[..., None], PLAIN, **o)
    if wet(m): stood(m, j0, g.uniform(.10, .15)); rusty(m, j0, .0, 18)
def watch(m, rng):
    """Where somebody sat up to see how high it would come: a chair turned to the window, a box for a table, a mug, and a book with a line in it for every evening. The window is towards +z."""
    r = own(rng); chair(m, r, 'oak', 'whole')
    c1, c2 = rgb('#7c4a3f'), rgb('#cdb98f')                       # a blanket over its back
    def f(u, v):                                             # it lies down the front of the slats, and hangs straight behind
        s = (v - .54) * .86; x = (u - .5) * .318; b = np.abs(s); y = .8960 - np.maximum(b - .014, 0) - .004 * (x / .16) ** 2 - .012 * np.sin(x * 14 + 1) * np.clip(b / .3, 0, 1); bow = -.036 * (1 - (x / .175) ** 2); top_ = -.283; h = np.clip(b / .014, 0, 1); k = .010 * (1 + np.sin(x * 46 + b * 5)) * np.clip(b / .12, 0, 1)
        return np.stack([x, y, bow + np.where(s > 0, np.interp(-y, -np.array([.90, .845, .72, .60, .46, .3]), [-.283, -.268, -.235, -.212, -.190, -.170]) + h * .020 + k, top_ - h * .017 - k)], -1)
    m.grid(f, 22, 40, lambda V: np.where(((np.arange(V.shape[1]) % 10) < 3)[None, :, None] | ((np.arange(V.shape[0]) % 8) < 2)[:, None, None], c2, c1) * (.88 + .22 * noise(V * 40))[..., None], CLOTH, True, flat=True, solid=False)
    with m.at((-.52, 0, .14), yaw=-7): crate(m, r, .44, lid=True)
    y = .639 * .44 / .62 + .001
    with m.at((-.58, y, .22), yaw=30): mug(m, r, '#3a5f73')
    with m.at((-.47, y, .06), yaw=16):                            # the book
        m.box((.225, .004, .160), '#4a2f26', CLOTH, 0, pos=(0, .002, 0), solid=False)
        for s in (-1, 1): m.grid(lambda u, v, s=s: np.stack([s * u * .106, .006 + .010 * np.sin(np.clip(u * 1.25, 0, 1) * math.pi) ** .6 * (1 - u * .4) + .001, (v - .5) * .150], -1), 8, 2, lambda V: rgb('#e6dcc0') * (.94 + .1 * noise(V * 50))[..., None], PLAIN, True, solid=False)
        with m.at(pitch=-90):
            H = lambda u: .006 + .010 * np.sin(np.clip(u * 1.25, 0, 1) * math.pi) ** .6 * (1 - u * .4) + .0016
            def ink(j):
                for i in range(j, len(m.P)): M, t = m.stack[-1]; q = local(m, i); q = np.stack([q[..., 0], q[..., 1], H(np.abs(q[..., 0]) / .106)], -1); m.P[i] = q @ M.T + t
            j = len(m.P)
            for i in range(9): h = -.060 + .0145 * i * (1 - i * .012); stroke(m, [(-.094, h), (-.052, h + .001), (-.014, h)], .0016, 0, '#2a3550', 4); stroke(m, [(-.010 - .075, h + .003), (-.082, h + .009)], .0012, 0, '#2a3550')          # each evening's line, higher than the last
            for i in range(5): stroke(m, [(.020 + k * .012, .052 - i * .016 + .0015 * (k % 2)) for k in range(6 if i < 4 else 3)], .0014, 0, '#2a3550', 3)
            ink(j)
        with m.at((.060, .0225, .02), yaw=62, pitch=0, roll=4): m.tube([(-.055, 0, 0), (.045, 0, 0), (.055, 0, 0)], [.0036, .0036, .0008], '#c39a3a', WOOD, 6, solid=False)
    with m.at((-.66, y, .02)): candle(m, r, .055)

def curtain(m, rng, w, h, c):
    """A pair on a pole along x at the origin, falling along -y, room side +z."""
    j0 = len(m.P)
    g = np.random.default_rng(int(w * 1000) + int(h * 77)); Z = .062; m.tube([(-w / 2 - .10, 0, Z), (w / 2 + .10, 0, Z)], .011, WOODC, WOOD, 12, solid=False); [m.ball(.020, WOODC, WOOD, (s * (w / 2 + .11), 0, Z), seg=12, rings=8, solid=False) for s in (-1, 1)]
    for s in (-1, 1):                                     # two iron brackets carry it
        x = s * (w / 2 + .075); m.box((.022, .070, .005), IRONB, METAL, .0015, pos=(x, -.012, .0025), solid=False); [nail(m, (x, y, .005), 2, 1, .0045, IRONL) for y in (-.038, .014)]; strap(m, [(x, -.030, .004), (x, -.030, .034), (x, -.013 - .003, Z), (x, 0, Z + .0155), (x, .009, Z + .0135)], .012, (1, 0, 0), IRONB, .004, METAL, 4)
    for s in (-1, 1):
        a = rng.uniform(0, 6); dye, tied = tint(c, rng), tint(c, rng, .6, .7); n = 7; at = np.linspace(.03, .97, n); e = np.r_[0, (at[1:] + at[:-1]) / 2, 1]; wv = g.uniform(.75, 1.25, n); top = -.030          # it hangs from seven rings, and falls in a fold from each
        X = lambda u, v, s=s: s * (w / 2 + .05 - (u + .016 * np.sin(v * 5 + a) * np.sin(u * math.pi)) * w * .40 * np.interp(v, [0, .10, .45, .575, .605, .66, .80, 1], [1, .99, .74, .46, .43, .47, .62, .70]))
        def f(u, v, s=s):
            ph = np.interp(u, np.sort(np.r_[at, e[1:-1]]), np.arange(2 * n - 1) * math.pi); am = np.interp(u, at, wv); deep = np.interp(v, [0, .06, .45, .59, .72, 1], [.35, .75, 1.0, .62, .95, 1.1]); fold = np.cos(ph); return np.stack([X(u, v) + s * .010 * np.sin(2 * ph) * deep, top - v * (h - .042 + top) + .006 * np.cos(ph) * (v < .02) - .020 * np.exp(-((v - .57) / .05) ** 2) * np.sin(u * math.pi), Z - .004 + .023 * fold * am * deep + .010 * np.sin(v * 9 + ph * .5) * v], -1)
        hem = lambda V, d=dye: d * np.where(np.abs(V[..., 1:2] - (top - (h - .042 + top) + .042)) < .003, .74, 1.)          # and a hem at the foot
        m.grid(f, 62, 18, hem, CLOTH, True, sway=lambda u, v: v * .10, solid=False)
        for q in at: x = float(X(np.array(q), np.array(0.))); m.tube([(x + .0015 * Sn(3 * b), .0045 + .0170 * C(b) - .0050, Z + .0170 * Sn(b)) for b in np.linspace(0, TAU, 17)], .0018, BRASS, METAL, 5, solid=False); m.tube([(x, -.0165, Z), (x, top - .006, Z - .004 + .008)], .0016, BRASS, METAL, 4, solid=False)
        v0 = .59; y0 = top - v0 * (h - .042 + top); b = np.linspace(0, TAU, 25); xo, xi = (float(X(np.array(q), np.array(v0))) for q in (0., 1.)); mid, hw = (xo + xi) / 2, abs(xo - xi) / 2 + .010; hook = xo + s * .055          # a band round all of it, and back to a hook in the wall
        strap(m, [(mid + hw * C(q), y0 + .010 * C(q) * s - .012 * Sn(q), Z - .004 + .034 * Sn(q)) for q in b[:-1]] + [(mid + hw, y0 + .010 * s, Z - .004)], .030, (0, 1, 0), tied, .003, CLOTH, 3); strap(m, [(xo + s * .008, y0 + .010, Z - .008), (xo + s * .034, y0 + .016, .040), (hook, y0 + .020, .022)], .014, (0, 1, 0), tied, .003, CLOTH, 3)
        m.tube([(hook, y0 + .020, 0), (hook, y0 + .020, .026), (hook, y0 + .034, .030)], .0032, BRASS, METAL, 6, solid=False), m.box((.020, .030, .003), BRASS, METAL, .001, pos=(hook, y0 + .020, .0015), solid=False)
    m.sheer = getattr(m, 'sheer', set()) | {i for i in range(j0, len(m.P)) if len(m.K[i]) and int(m.K[i][0]) == CLOTH}

def desk(m, rng, ajar=None):
    """A two-seat school desk with its bench, facing -z: cast ironwork, two lids that lift, and everybody who ever sat there. ajar: a swollen copybook holds one lid open."""
    r = own(rng); wt = wet(m); j0 = len(m.P); o = dict(solid=False); tn = math.tan(math.radians(9)); top = lambda z: .70 - (z + .02) * tn - .0115; wood = OAK
    for s in (-1, 1):
        x = s * .50; I = lambda pts, t=.026, w=.012: strap(m, [(x, a, b) for b, a in pts], w, (1, 0, 0), IRONB, t, METAL, 6)
        I([(-.27, .014), (0, .014), (.35, .014), (.66, .014)], .028, .034); I([(-.235, .02), (-.20, .10), (-.10, .38), (-.13, .50), (-.19, .572)]); I([(.13, .02), (.10, .10), (-.02, .36), (.02, .48), (.12, .572)]); I([(-.215, .565), (.15, .565)], .016, .030)
        I([(.50, .02), (.455, .14), (.49, .27), (.545, .388)]); I([(.42, .384), (.665, .384)], .014, .030); I([(.10, .10), (.20, .15), (.35, .13), (.468, .11)], .018)
        a = np.linspace(.3, 5.6, 15); I([(-.052 + .046 * C(q) * (1 - q * .07), .205 + .046 * Sn(q) * (1 - q * .07)) for q in a], .010, .010); I([(-.135, .29), (-.05, .252), (.030, .27)], .012, .010)          # a scroll where the legs cross
        for z in (-.24, .30, .63): nail(m, (x + s * 0, .028, z), 1, 1, .008, IRONL)
    m.tube([(-.50, .13, -.185), (.50, .13, -.185)], .008, IRONB, METAL, 8, **o); m.tube([(-.50, .37, .548), (.50, .37, .548)], .007, IRONB, METAL, 8, **o)
    z0, z1, yb = -.268, .186, .575                             # the box under the lids: its ends slope with them
    for s in (-1, 0, 1):
        q = [(z0, yb), (z1, yb), (z1, top(z1)), (z0, top(z0))]; xa, xb = s * .552 - .009, s * .552 + .009
        for x, n in ((xa, -1), (xb, 1)): m.quad(*[(x, b, a) for a, b in q], tint(wood, r, .92, 1.0), WOOD, (n, 0, 0), solid=False)
        m.quad((xa, q[3][1], z0), (xb, q[3][1], z0), (xb, q[2][1], z1), (xa, q[2][1], z1), wood, WOOD, (0, 1, 0), solid=False)
    m.box((1.122, top(z1) - yb, .018), tint(wood, r), WOOD, .004, pos=(0, (top(z1) + yb) / 2, z1), fine=True, **o); m.box((1.122, top(z0) - yb, .016), tint(wood, r), WOOD, .004, pos=(0, (top(z0) + yb) / 2, z0), fine=True, **o); m.box((1.10, .012, z1 - z0), WOODD, WOOD, 0, pos=(0, yb + .009, (z0 + z1) / 2), **o)
    with m.at((0, .70, -.02), pitch=9):
        m.box((1.15, .023, .078), tint(wood, r, .85, .95), WOOD, .005, pos=(0, .001, -.262), fine=True, **o); m.box((1.02, .0030, .011), '#4a2f1b', WOOD, 0, pos=(0, .0128, -.240), **o)          # the ridge, and a groove for pens
        for s in (-1, 1):
            with m.at((s * .30, .0128, -.274)):
                m.lathe([(.0245, -.004), (.0245, .0014), (.0225, .0026), (.0165, .0026), (.0140, .0010), (.0130, -.010)], '#d9d3c2', PLAIN, 18, flip=False, **o); m.lathe([(.0140, -.0045), (0, -.0045)], '#1f2233', PLAIN, 18, flip=False, **o); m.N[-1] = np.abs(m.N[-1])
                if s > 0: m.box((.050, .0022, .030), BRASS, METAL, .001, pos=(.026, .0040, .002), **o); m.ball(.0035, BRASS, METAL, (.046, .007, .002), seg=8, rings=5, solid=False)          # one still has its slide
        up = r.uniform(6.6, 8.6) if (wt and r.random() < .4 if ajar is None else ajar) else 0; love, sums, ink = r.random() < .45 or up, r.random(2) < .5, (r.uniform(-.10, .12), r.uniform(.06, .13)); side = r.choice([-1, 1]); names = list(r.permutation(['INES', 'OSKAR', 'LUCA', 'BRUNO', 'PIA', 'ELSA', 'NICO', 'GRETA']))
        for s in (-1, 1):
            with m.at((s * .288, -.0005, -.221), pitch=-(up if s == side else 0)):
                for i in range(2): plank(m, (.482, .021, .2255), wood, (0, 0, .114 + i * .2265), r, .004, .04, solid=False)
                for x in (-1, 1): plank(m, (.040, .022, .454), wood, (x * .2625, .0003, .2275), r, .004, .03, solid=False)
                for x in (-.17, .17): m.box((.052, .0022, .030), BRASS, METAL, 0, pos=(x, .0112, .006), **o); [nail(m, (x + a, .0122, .012), 1, 1, .0028, BRASS) for a in (-.016, .016)]; m.tube([(x - .026, .0115, -.0045), (x + .026, .0115, -.0045)], .0042, BRASS, METAL, 7, **o)
                with m.at((0, .0112, .2275), pitch=-90):          # drawn on the lid, reading from the bench
                    def cut(text, x, y, h, a):
                        with m.at((x, y, 0), roll=a):
                            u = 0
                            for ch in text:
                                S, w = capital(ch)
                                for q in S:
                                    q = np.array(q)[::max(1, len(q) // 6)] if len(q) > 6 else np.array(q); q = [(u + b * h * .9, np.clip(c, 0, 1) * h) for b, c in q]
                                    stroke(m, [(b + .0009, c - .0011) for b, c in q], h * .105, .0004, mix(wood, '#e2bd86', .75), 3); stroke(m, q, h * .115, .0007, '#3a2212', 3)
                                u += (w + .16) * h
                    cut(names.pop(), r.uniform(-.20, -.10), r.uniform(.02, .12), r.uniform(.026, .036), r.normal(0, 9)); cut(names.pop()[:1], .06, r.uniform(-.09, .0), .030, r.normal(0, 14))
                    if s == side and love: x, y = .02, .10; cut(names.pop()[:1], x - .055, y, .032, 6); cut(names.pop()[:1], x + .040, y, .032, -5); h_ = [(0, -.030), (-.032, .006), (-.022, .030), (0, .016), (.022, .030), (.032, .006), (0, -.030)]; [stroke(m, [(x + .012 + a * 1.9 + d, y + .012 + b * 1.7 - d) for a, b in h_], .0032, e, c, 4) for d, e, c in ((.0010, .0004, mix(wood, '#e2bd86', .75)), (0, .0007, '#3a2212'))]
                    if sums[int(s > 0)] or up: [stroke(m, q, .0026, .0006 + .0002 * (k > 3), '#3a2212') for k, q in enumerate([[(.15 + i * .012, -.14), (.153 + i * .012, -.115)] for i in range(4)] + [[(.143, -.137), (.196, -.118)]])]          # days left, perhaps
                    if s != side: blot(m, *ink, r.uniform(.016, .036), .0005, mix(wood, '#1d2340', .84), r); blot(m, ink[0] + .08, ink[1] + .05, .011, .0005, mix(wood, '#1d2340', .8), r, 9, 2)
                    for i in range(4): a = r.uniform(-.2, .2), r.uniform(-.18, .18); q = r.uniform(0, 3); stroke(m, [a, (a[0] + .06 * C(q), a[1] + .06 * Sn(q))], .0011, .0003, mix(wood, '#e2bd86', .6))
        if up:                                                   # a copybook, swollen, is what's holding it open
            with m.at((side * .30, .0045, .160), yaw=side * 8): m.box((.20, .030, .15), '#cbb98f', PLAIN, 0, solid=False); m.box((.206, .003, .156), str(r.choice(['#4f6f86', '#8f4a3c', '#5f7350'])), CLOTH, 0, pos=(0, .0165, 0), solid=False)
    for i in range(2): plank(m, (1.15, .026, .125), wood, (0, .404, .48 + i * .13), r, .008, .1, nails=((-.87, 0), (.87, 0)), face=1, solid=False)
    if wt: rusty(m, j0, -.15, 22, .20); stood(m, j0, r.uniform(.10, .14)); silt(m, -.55, .42, .10, .605, r, .010, 'lf' if side > 0 else 'l', 9, .45, y=.4172)
    m.box((1.02, .72, .40), WOODL, WOOD, pos=(0, .36, .03)); drop(m); m.box((1.02, .41, .36), WOODL, WOOD, pos=(0, .205, .41)); drop(m)          # slimmer to walk into than to look at: between one row and the next there's just room for somebody

def felloe(m, r0, r1, th, a0, a1, color, n=6, kind=DEAD):
    """One of the curved pieces that make a wooden rim, lying flat about y: sawn from a plank, so the grain runs round it."""
    q = np.linspace(a0, a1, n + 1); D = np.stack([np.cos(q), q * 0, np.sin(q)], 1); up = np.array([0, th / 2, 0]); b = .012; P, N, A, B = [], [], [], []
    def strip(f, g, nf, w0, w1):
        for i in range(n):
            quad = [f[i], f[i + 1], g[i + 1], g[i]]; s_ = [q[i] * r1, q[i + 1] * r1, q[i + 1] * r1, q[i] * r1]; w = [w0, w0, w1, w1]; nn = [nf(i), nf(i + 1), nf(i + 1), nf(i)]
            for t in ((0, 1, 2), (0, 2, 3)): P.append([quad[j] for j in t]); N.append([nn[j] for j in t]); A.append([s_[j] for j in t]); B.append([w[j] for j in t])
    W = r1 - r0
    for s in (-1, 1):
        strip(D * (r0 + b) + up * s, D * (r1 - b) + up * s, lambda i: np.array([0, s, 0.]), 0, W)
        strip(D * (r1 - b) + up * s, D * r1 + up * s * (1 - 2 * b / th), lambda i: norm(D[i] + (0, s, 0)), W, W + b); strip(D * (r0 + b) + up * s, D * r0 + up * s * (1 - 2 * b / th), lambda i: norm(-D[i] + (0, s, 0)), 0, -b)
    lo, hi = -up * (1 - 2 * b / th), up * (1 - 2 * b / th); strip(D * r1 + lo, D * r1 + hi, lambda i: D[i], W + b, W + th); strip(D * r0 + lo, D * r0 + hi, lambda i: -D[i], -b, -th)
    for i, s in ((0, -1), (n, 1)):
        t = np.array([-D[i][2], 0, D[i][0]]) * s; quad = [D[i] * r0 - up, D[i] * r1 - up, D[i] * r1 + up, D[i] * r0 + up]
        for j in ((0, 1, 2), (0, 2, 3)): P.append([quad[k] for k in j]); N.append([t] * 3); A.append([(0, .02, .02, 0)[k] for k in j]); B.append([(0, W, W, 0)[k] for k in j])
    m.tris(P, N, color, kind, 0, False, (np.array(A), np.array(B)))

def waterwheel(m, rng, R=3.3, W=1.5):
    """An iron-bound breast wheel turning about z."""
    n = 24
    for s in (-1, 1):
        with m.at((0, 0, s * W / 2), pitch=90):
            for i in range(8): felloe(m, R - .46, R, .10, (i + .5) * TAU / 8 + .003, (i + 1.5) * TAU / 8 - .003, tint('#8d7459', rng, .80, 1.12))
            for r in (R + .004, R - .46): m.lathe([(r - .012, -.058), (r + .012, -.058), (r + .012, .058), (r - .012, .058), (r - .012, -.058)], IRONB, METAL, 48, solid=False)
        for i in range(8):
            a = i * TAU / 8 + .13; c = np.array([C(a), Sn(a), 0]); z = np.array([0, 0, s * (W / 2 + (.09 if i % 2 else -.09))]); beam(m, c * .12 + z, c * (R - .08) + z, .15, .10, '#8a7258', rng, .012, 0, DEAD)
            q = c * (R - .23) + np.array([0, 0, s * (W / 2 + .06)]); m.ball(.035, IRONB, METAL, tuple(q), seg=8, rings=5, solid=False)
        for i in range(8):                                    # straps over the joints in the rim
            a = (i + .5) * TAU / 8
            with m.at(((R - .23) * C(a), (R - .23) * Sn(a), s * (W / 2 + .058)), roll=math.degrees(a)): m.box((.40, .10, .014), IRONB, METAL, .004, solid=False)
    for i in range(n):                                        # buckets: a sloping floor and a riser, some boards gone
        a = i * 360 / n
        with m.at(roll=a):
            for k in range(3):
                if rng.random() < .10: continue
                with m.at((R - .13, .0, 0), roll=-52): plank(m, (.15, .028, W - .085), '#9a8468', (-.23 + k * .155, 0, 0), rng, .006, .15, solid=False, kind=DEAD)
            if rng.random() > .08: plank(m, (.028, 2 * math.pi * (R - .44) / n - .01, W - .085), '#77634e', (R - .44, -.34, 0), rng, .006, .1, solid=False, kind=DEAD)
    with m.at((0, 0, -W / 2 - .85), pitch=90): m.lathe([(0, 0), (.175, 0), (.19, .02), (.19, W + 1.33), (.175, W + 1.35), (0, W + 1.35)], '#7d6a55', DEAD, 20, solid=False); [m.lathe([(.19, y), (.215, y), (.215, y + .09), (.19, y + .09)], IRONB, METAL, 12, solid=False) for y in (.02, .5, .85, W + .75, W + 1.22)]
    for i in range(14):                                       # weed still hanging from the rim
        a = rng.uniform(0, TAU); z = float(rng.choice([-1, 1])) * W / 2; L = rng.uniform(.2, .6); x, y = (R - .02) * C(a), (R - .02) * Sn(a); m.tube([(x, y, z), (x + .02, y - L * .5, z + .02), (x, y - L, z)], [.014, .010, .004], WEEDC, CLOTH, 4, solid=False)

def millrace(m, rng, far, h0, hb):
    """What carries the wheel's axle along +z from the wall at the origin: a frame on the quay at z = hb, a pier in the river at z = far. h0: from the axle down to the quay."""
    m.tube([(0, 0, -.3), (0, 0, far - 1.4)], .155, '#7d6a55', DEAD, 28, solid=False)
    m.box((.92, .92, .10), STN, STONE, .02, pos=(0, 0, .01), solid=False, fine=True)                 # a stone let into the wall, and the cast bearing bolted to it
    with m.at((0, 0, .06), pitch=90):
        m.lathe([(.36, 0), (.36, .022), (.35, .030), (.245, .034), (.225, .050), (.215, .110), (.205, .122), (.175, .122), (.168, .114), (.168, .06)], IRONB, METAL, 44, solid=False)
        for i in range(8):
            a = i * TAU / 8 + .39
            with m.at((.298 * C(a), .030, .298 * Sn(a)), yaw=-math.degrees(a)): m.lathe([(.034, 0), (.034, .005), (.022, .006)], IRONB, METAL, 16, solid=False); m.lathe([(.021, .004), (.021, .022), (.017, .026), (0, .027)], IRONB, METAL, 6, solid=False)
            with m.at((0, 0, 0), yaw=-math.degrees(a) + 22.5): m.box((.10, .050, .016), IRONB, METAL, .004, pos=(.262, .052, 0), solid=False)
    for z in (.30, hb - .24, hb + .24): m.tube([(0, 0, z - .03), (0, 0, z + .03)], .164, IRONB, METAL, 28, solid=False)
    for s in (-1, 1): beam(m, (s * .62, -h0, hb), (s * .20, .16, hb), .20, .22, WOODD, rng, .012, .06, solid=True); m.box((.42, .16, .42), STN, STONE, .02, pos=(s * .62, -h0 + .06, hb), solid=False)
    m.box((1.10, .20, .26), WOODC, WOOD, .014, pos=(0, -.27, hb), solid=False, fine=True); m.box((.44, .13, .216), IRONB, METAL, .012, pos=(0, -.165, hb), solid=False, fine=True); m.lathe([(0, 0)], STN) if False else None
    y0 = -h0 - 3.6; rows = 11; H_ = -.16 - y0                     # the pier: courses stepping in, a cap with the bearing
    for i in range(rows):
        t = i / rows; w, d = 1.9 - .5 * t, .95 - .22 * t; y = y0 + (i + .5) * H_ / rows; n = 2 + i % 2
        for k in range(n): m.box((w / n - .012, H_ / rows - .012, d), tint(STN, rng, .78, 1.05), STONE, .022, pos=(-w / 2 + (k + .5) * w / n, y, far), solid=False)
    m.box((1.6, H_, .8), STN2, STONE, pos=(0, y0 + H_ / 2, far)); drop(m); m.box((1.55, .16, .86), CREAM, STONE, .03, pos=(0, -.24 + .0, far), solid=False, fine=True); m.box((.46, .15, .30), IRONB, METAL, .012, pos=(0, -.12, far), solid=False, fine=True)


def tree(m, rng, s=1.0, color='#8d7d6c', vox=.036, land=lambda x, z: 0 * x, reach=1.0):
    """A drowned plane tree, long bare of bark. Trunk, roots and limbs are one skin, so each grows out of the last. `land` is the ground round it, `reach` how far the roots go. Returns the twig points."""
    from skimage.measure import marching_cubes
    col, tips, limbs, twigs = rgb(color), [], [], []
    def grow(p, d, L, r, k):
        n = 14 if k == 0 else 9; bend = rng.normal(0, .55 if k else .16, 3); P = [np.asarray(p, float)]; d = norm(np.asarray(d, float)); D = [d]
        for i in range(n): d = norm(d + bend / n + np.array([0, (.35 if k else .1) / n, 0]) + rng.normal(0, [.045, .10, .13, .15][k], 3)); P.append(P[-1] + d * L / n); D.append(d)
        P, D = np.array(P), np.array(D); t = np.linspace(0, 1, n + 1); rr = r * (1 - t * (.40 if k < 2 else .62 if k == 2 else .85))
        (twigs if k == 3 else limbs).append((P, rr))
        if k == 3: tips.extend(P[4:]); return
        if k: tips.extend(P[6:])
        for a in range(4 if k < 2 else 3):
            i = n if a == 0 else int(rng.integers(n - 4, n)) if k == 0 else int(rng.integers(3, n - 1)); side = norm(np.cross(D[i], rng.normal(0, 1, 3))) if a else norm(rng.normal(0, 1, 3)); turn = (.45 if a == 0 else rng.uniform(.8, 1.25)) * (1.1 if k == 0 else 1)
            if k == 0: q = a * TAU / 4 + .5 + rng.normal(0, .2); side = np.array([C(q), .1, Sn(q)]); turn = [.55, 1.0, .8, 1.15][a]
            grow(P[i], norm(D[i] + side * turn), L * (rng.uniform(.80, 1.0) if k == 0 else rng.uniform(.60, .78)), rr[i] * (.90 if a == 0 else .64), k + 1)
    grow(np.array([.0, -.3, 0]), np.array([.06, 1, .03]), 3.1, .43, 0); trunk = limbs[0][0]
    first = len(limbs)
    def root(a, far, thick, start=None):                     # out of the flare, along the ground with its back showing, now under, now over, and away
        d = np.array([.06, .22, .40, .62, .86, 1.12, 1.40, 1.70, 2.0]) * far; up = np.array([.86, .44, .20, .070, .012, .020, -.030, -.055, -.17]); w = thick * np.array([1.15, 1.0, .82, .64, .53, .44, .35, .26, .16])
        a = a + np.cumsum(rng.normal(0, .17, 9)) * np.linspace(0, 1, 9); x, z = d * np.cos(a), d * np.sin(a)
        if start is not None:                                # one that leaves another
            r = np.hypot(start[0], start[2]); g = d > r + .12; d, up, w = d[g], up[g], w[g]; x, z = start[0] + (d - r) * np.cos(a[g]), start[2] + (d - r) * np.sin(a[g])
        P = np.stack([x, np.asarray(land(x, z)) + up + rng.normal(0, .014, len(d)) * (d > .6), z], 1)
        if start is not None: P, w = np.vstack([start, P]), np.r_[w[0] * 1.05, w]
        X = curve(P, 3); limbs.append((X, np.interp(np.linspace(0, 1, len(X)), np.linspace(0, 1, len(w)), w))); return P
    for i in range(7):
        a = i * TAU / 7 + rng.normal(0, .20); far, thick = reach * rng.uniform(.82, 1.12), rng.uniform(.15, .235); P = root(a, far, thick)
        if reach > 1.2 or i % 3 == 0: q = P[3 + i % 2]; root(math.atan2(q[2], q[0]) + rng.choice([-1, 1]) * rng.uniform(.45, .75), far * rng.uniform(.85, 1.0), thick * .72, q)
    rooted = len(limbs) - first; limbs.append((np.array([[0, -.75, 0], [0, -.3, 0], [.01, .1, 0]]), np.array([.50, .47, .43])))          # and the foot of the trunk itself, to below the lowest ground
    for i, a in ((12, 5.6),):            # limbs that came down long ago
        e = np.array([C(a), .45, Sn(a)]); limbs.append((np.array([trunk[i], trunk[i] + e * .34, trunk[i] + e * .46]), np.array([.13, .11, .095])))
    def near(p, P, r):                                       # distance to one limb, how far along, and its thickness there
        a, b = P[:-1], P[1:]; ab = b - a; h = np.clip(((p[:, None] - a) * ab).sum(-1) / (ab * ab).sum(-1), 0, 1); d = np.linalg.norm(p[:, None] - a - ab * h[..., None], axis=-1); rad = r[:-1] + (r[1:] - r[:-1]) * h; k = (d - rad).argmin(1); I = np.arange(len(p)); return (d - rad)[I, k], k + h[I, k], rad[I, k]
    lo = np.min([P.min(0) - r.max() for P, r in limbs], 0) - .15; hi = np.max([P.max(0) + r.max() for P, r in limbs], 0) + .15; lo[1] = max(lo[1], -.32 if reach < 1.2 else -.80); shape = np.ceil((hi - lo) / vox).astype(int) + 1; F = np.full(shape, .3, np.float32)
    for P, r in limbs:
        for i in range(0, len(P) - 1, 3):                    # a few joints at a time, so that only the space near them is measured
            Q, q = P[i:i + 4], r[i:i + 4]; k = .55 * q.min() + .02; g = q.max() + k + .06; A = np.maximum(((Q.min(0) - g - lo) / vox).astype(int), 0); B = np.minimum(((Q.max(0) + g - lo) / vox).astype(int) + 2, shape); sl = tuple(slice(*x) for x in zip(A, B))
            if (B <= A).any(): continue
            p = np.stack(np.meshgrid(*[np.arange(a_, b_) for a_, b_ in zip(A, B)], indexing='ij'), -1).reshape(-1, 3) * vox + lo; d = near(p, Q, q)[0].reshape(B - A); f = F[sl]; k = k if i == 0 else .02; h = np.maximum(k - np.abs(f - d), 0) / k; F[sl] = np.minimum(f, d) - h * h * k * .25
    V, T, _, _ = marching_cubes(F, 0.0, spacing=(vox,) * 3); V = V + lo
    D = np.stack([near(V, P, r)[0] for P, r in limbs], 1); R = np.stack([near(V, P, r)[2] for P, r in limbs], 1); w = np.exp(-np.maximum(D, 0) / .04) + 1e-9; rad = (R * w).sum(1) / w.sum(1); own = D.argmin(1)
    def normals(V):
        f = np.cross(V[T[:, 1]] - V[T[:, 0]], V[T[:, 2]] - V[T[:, 0]]); N = np.zeros_like(V)
        for i in range(3): np.add.at(N, T[:, i], f)
        return norm(N)
    N = normals(V); out = np.sign((N * (V - np.stack([limbs[o][0][np.argmin(((limbs[o][0] - v) ** 2).sum(1))] for v, o in zip(V, own)]))).sum(1).mean())
    if out < 0: T = T[:, ::-1]; N = -N
    e = np.abs(noise(V * (7, .85, 7) + 9) - .5); V = V + N * (rad * (.34 * (fbm(V * (3.0, .7, 3.0) + 3, 3) - .5) - .55 * (.13 - e).clip(0)))[:, None]; N = normals(V)       # fluted, and cracked as it dried
    K = col * (.74 + .46 * fbm(V * (3.5, .8, 3.5) + 5, 3))[:, None] * np.where((noise(V * (2, .9, 2) + 7) > .66)[:, None], (1.14, 1.12, 1.05), 1) * (1 - 2.2 * (.13 - e).clip(0))[:, None]
    U, W = np.zeros(T.shape), np.zeros(T.shape); mid = V[T].mean(1); o = np.stack([near(mid, P, r)[0] for P, r in limbs], 1); o[:, first:first + rooted] += .30 * np.clip((mid[:, 1:2] - np.asarray(land(mid[:, 0], mid[:, 2])).reshape(-1, 1) + .02) / .34, 0, 1); o = o.argmin(1)       # the grain runs along whichever limb a facet is nearest
    for i, (P, r) in enumerate(limbs):
        g = o == i
        if not g.any(): continue
        ax = norm(P[-1] - P[0]); x = norm(np.cross(ax, (.31, .2, 1))); y = np.cross(ax, x); q = V[T[g]]; t = near(q.reshape(-1, 3), P, r)[1]; c = np.stack([np.interp(t, np.arange(len(P)), P[:, a]) for a in range(3)], 1).reshape(q.shape); a = np.arctan2(((q - c) @ y), ((q - c) @ x)); a = a[:, :1] + (a - a[:, :1] + math.pi) % TAU - math.pi
        U[g] = t.reshape(-1, 3) * np.linalg.norm(P[1] - P[0]) * s + i * 1.7; W[g] = a * r.mean() * s
    with m.at(scale=s):
        m.tube([(0, -.2, 0), (.03, 1.2, .01), (.08, 2.6, .05)], [.62, .44, .36], color, WOOD, 8); drop(m)
        m.tris(V[T], N[T], K[T], DEAD, 0.0, False, (U, W))
        for P, r in twigs: m.tube(P[::2], np.maximum(r[::2], .004), col * rng.uniform(.8, 1.05), DEAD, 5, solid=False)
    return tips

def treebench(m, rng, r=1.75, n=8):
    """A slatted seat right round a trunk, with a back."""
    for k in range(n):
        with m.at(yaw=k * 360 / n):
            t = math.tan(math.pi / n)
            j = len(m.P); mitre = lambda c: (lambda p: np.stack([p[:, 0] * p[:, 2] / c, p[:, 1], p[:, 2]], 1))          # sawn to meet the next side's along the corner
            for i in range(4):
                z = r + i * .118; plank(m, (2 * z * t - .008, .032, .108), WOODL, (0, .455 - .004 * i, z), rng, .006, .12, solid=False); m.bent(mitre(z), j); j = len(m.P)
            for i in range(3): z = r - .10 - i * .035; plank(m, (2 * z * t - .008, .085, .024), WOODL, (0, .60 + i * .125, z), rng, .005, .1, solid=False); m.bent(mitre(z), j); j = len(m.P)
            m.box((2 * r * t, .05, .48), WOODL, WOOD, pos=(0, .45, r + .18)); drop(m, .040)
        with m.at(yaw=(k + .5) * 360 / n):
            q = 1 / math.cos(math.pi / n); a, b = (r - .06) * q, (r + .42) * q
            rod(m, [(0, 0, b), (0, .16, b - .06), (0, .36, b - .02), (0, .425, b - .08), (0, .425, a + .04), (0, .62, a - .09), (0, .90, a - .17)], .019, IRONB, n=4); rod(m, [(0, 0, a), (0, .20, a + .07), (0, .42, a + .02)], .019, IRONB, n=4); rod(m, [(0, .16, b - .06), (0, .26, (a + b) / 2), (0, .13, a + .05)], .012, IRONB, n=4)
            for z in (a, b): m.lathe([(0, 0), (.045, 0), (.045, .012), (.02, .02)], IRONB, METAL, 8, solid=False) if False else m.box((.07, .016, .07), IRONB, METAL, .004, pos=(0, .008, z), solid=False)

def bandstand_base(m, rng, R=3.1):
    """Coursed stone sides, moulded edge, boarded floor. Eight-sided, corners on the axes."""
    ap = math.cos(math.pi / 8)
    m.lathe([(0, 0), (R + .10, 0), (R + .10, .80), (0, .80)], STN, STONE, 8); drop(m)
    for k in range(8):
        with m.at(yaw=k * 45 + 22.5):
            def course(rr, y0, y1, c, d=.30, lens=.55, off=0.0, b=.018):
                z = rr * ap; W = 2 * rr * math.sin(math.pi / 8); n = max(2, round(W / lens)); x = -W / 2; ws = rng.uniform(.8, 1.2, n); ws *= W / ws.sum()
                for w in ws: m.box((w - .012, y1 - y0 - .010, d), tint(c, rng, .82, 1.1), STONE, b, pos=(x + w / 2, (y0 + y1) / 2 + .003 + .003 * (k % 2), z - d / 2 + rng.normal(0, .004)), solid=False); x += w          # where two sides meet at a corner one lies a hair above the other
            course(R + .38, 0, .16, STN2, .45, .9); course(R + .08, .16, .42, STN, .28, .55); course(R + .08, .42, .68, STN, .28, .62); course(R + .24, .68, .82, CREAM, .60, 1.1, b=.028)
            m.box((2 * (R + .20) * math.sin(math.pi / 8), .10, .56), '#84786a', STONE, 0, pos=(0, .745, (R + .21) * ap - .28), solid=False)          # what the edging is bedded in
            W = 2 * (R + .06) * math.sin(math.pi / 8); m.box((W, .7, .05), '#5b5147', STONE, 0, pos=(0, .35, (R - .02) * ap), solid=False)
            if k == 0 or k == 5: pass
            else:                                            # a grating to let the floor breathe
                for i in range(5): m.box((.016, .16, .02), IRONB, METAL, 0, pos=(-.10 + i * .05, .42, (R + .08) * ap + .012), solid=False)
                m.box((.27, .20, .012), INK, PLAIN, 0, pos=(0, .42, (R + .08) * ap + .004), solid=False)
    r = R - .12; n = int(2 * r * ap / .135)
    for i in range(n):
        z = -r * ap + (i + .5) * 2 * r * ap / n; hw = min(r * ap, r * ap * math.sqrt(2) - abs(z)); plank(m, (2 * hw - .01, .03, 2 * r * ap / n - .004), WOODL, (0, .795, z), rng, .004, .05, solid=False)
    m.lathe([(R - .1, .79), (0, .79)], WOODD, WOOD, 8, solid=False)

def bandstand_roof(m, rng, R=3.1, col='#4f7f7a'):
    """Zinc in bays with rolled seams, ribs below, a fretted valance and a lantern on top."""
    ap = math.cos(math.pi / 8); ro, ho, hm, rt, ht = R + .62, 3.42, 3.95, .52, 4.98
    prof = lambda v: (ro + (rt - ro) * v, ho + (ht - ho) * (.30 * v + .70 * v * v))          # it sweeps up
    for k in range(8):
        a0, a1 = k * TAU / 8, (k + 1) * TAU / 8; e0, e1 = np.array([C(a0), 0, Sn(a0)]), np.array([C(a1), 0, Sn(a1)]); nm = np.array([C((a0 + a1) / 2), 0, Sn((a0 + a1) / 2)]); hue = tint('#5f9a90' if k % 2 else '#568f88', rng, .94, 1.06)
        def f(u, v, o=0.0): r, h = prof(v); return (e0 * (1 - u[..., None]) + e1 * u[..., None]) * r[..., None] + np.stack([0 * u, h + o, 0 * u], -1)
        m.grid(f, 6, 9, lambda V: hue * (.88 + .24 * fbm(V * 1.5, 3))[..., None], METAL, solid=False); up = m.stack[-1][0]; m.N[-1] = m.N[-1] * np.sign((m.N[-1] @ up)[..., 1:2] + 1e-9)
        m.grid(lambda u, v: f(u, v, -.036), 6, 9, '#33291f', WOOD, solid=False); m.N[-1] = -m.N[-1] * np.sign((m.N[-1] @ up)[..., 1:2] + 1e-9)
        at = np.linspace(0, .97, 25); g_ = .0045 / 3.3
        for j, (v0, v1) in enumerate(zip(at, at[1:])):          # lined with narrow boards, painted the colour of the sky they keep off
            if rng.random() < .035: continue
            q = np.array([f(np.array(u_), np.array(v_), -.05 - .004 * rng.random()) for u_, v_ in ((0, v0 + g_), (1, v0 + g_), (1, v1 - g_), (0, v1 - g_))]); T = np.array([q[[0, 1, 2]], q[[0, 2, 3]]]); nn = np.cross(q[1] - q[0], q[3] - q[0])
            if nn[1] > 0: T = T[:, ::-1]; nn = -nn
            d_ = norm(q[1] - q[0]); s_ = norm(np.cross(nn, d_)); mid = q.mean(0); m.tris(T, np.broadcast_to(norm(nn), T.shape), tint('#a7c0bf', rng, .84, 1.08), PAINT, solid=False, grain=((T - mid) @ d_, (T - mid) @ s_))
        v = np.linspace(0, 1, 10)
        for u in (.25, .5, .75): m.tube(f(np.full(10, u), v, .012), .014, hue * .92, METAL, 5, solid=False)
        m.tube(f(np.zeros(10), v, .02), .036, col, METAL, 7, solid=False); m.tube(f(np.zeros(10), v, -.10), .045, WOODD, WOOD, 6, solid=False); m.tube(f(np.full(10, .5), v, -.085), .032, WOODD, WOOD, 5, solid=False)
        p, q = e0 * ro + (0, ho, 0), e1 * ro + (0, ho, 0); g = np.linspace(0, 1, 5)[:, None]; m.tube(p + (q - p) * g + (0, .0, 0), .042, col, METAL, 8, solid=False)
        L = np.linalg.norm(q - p); t = (q - p) / L; n = 9
        for i in range(n):                                   # the valance: a row of drops with a hole in each
            c = p + t * L * (i + .5) / n - (0, .04, 0); w = L / n; s = np.linspace(0, math.pi, 7); pts = [c - t * w * .49, *[c - t * w * .49 * C(x) - np.array([0, .07 + .075 * Sn(x), 0]) for x in s], c + t * w * .49]
            for sg in (-1, 1): m.tris([[pts[0] + nm * .006 * sg, pts[j] + nm * .006 * sg, pts[j + 1] + nm * .006 * sg] for j in range(1, len(pts) - 1)], [[tuple(nm * sg)] * 3] * (len(pts) - 2), CREAM, METAL, solid=False)
            m.ball(.017, INK, METAL, tuple(c - np.array([0, .075, 0]) + nm * .0), seg=6, rings=4, solid=False); m.ball(.018, col, METAL, tuple(c - np.array([0, .143, 0])), seg=6, rings=4, solid=False)
    m.lathe([(rt + .10, ht - .06), (rt + .12, ht), (rt - .04, ht + .05), (rt - .10, ht + .10), (rt - .10, ht + .42), (rt + .02, ht + .46), (rt + .06, ht + .50), (.30, ht + .70), (.12, ht + .95), (.06, ht + 1.02)], col, METAL, 8, solid=False)
    for k in range(8):
        with m.at(yaw=k * 45 + 22.5):
            for y in range(4): m.box((.24, .03, .03), CREAM, METAL, .004, pos=(0, ht + .16 + y * .065, (rt - .10) * ap + .006), solid=False)
    m.lathe([(rt - .11, ht + .02), (rt - .12, ht + .40), (rt - .08, ht + .45), (.26, ht + .64), (.05, ht + .92), (0, ht + .92)], WOODC, WOOD, 8, solid=False, flip=False); inward(m)          # and its inside, boarded
    for k in range(8):
        a = k * TAU / 8; m.tube([(C(a) * (rt - .125), ht - .10, Sn(a) * (rt - .125)), (C(a) * (rt - .125), ht + .42, Sn(a) * (rt - .125)), (C(a) * .05, ht + .86, Sn(a) * .05)], .026, WOODD, WOOD, 5, solid=False)
    m.lathe([(rt + .02, ht - .10), (rt - .10, ht - .06), (rt - .10, ht + .03)], WOODD, WOOD, 8, solid=False); inward(m)
    m.lathe([(0, ht + .985), (.05, ht + 1.0), (.045, ht + 1.12), (.13, ht + 1.24), (.13, ht + 1.32), (.045, ht + 1.44), (.03, ht + 1.60), (.012, ht + 2.0), (0, ht + 2.02)], MUST, METAL, 12, solid=False)
    m.lathe([(0, ho + .35), (.20, ho + .42), (.24, ho + .52), (.16, ho + .62), (.05, ho + .70), (.04, ht + .1)], WOODC, WOOD, 12, solid=False)          # the boss the ribs meet at


# what is cloth and not only soft: bread and string are CLOTH too
def weave(f, by):
    def g(m, *a, **k): j = len(m.P); out = f(m, *a, **k); m.woven(j, by); return out
    g.__doc__, g.__name__ = f.__doc__, f.__name__; return g
bed, curtain, garment, fabric = (weave(f, .15) for f in (bed, curtain, garment, fabric)); sack, stall = weave(sack, .30), weave(stall, .30)

KINDS = dict(table=table, chair=chair, bed=bed, shelf=shelf, stove=stove, counter=counter, barrel=barrel, crate=crate, bench=bench, pew=pew)
