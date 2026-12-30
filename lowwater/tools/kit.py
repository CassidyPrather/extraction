"""Mesh kit: bevelled solids, walls with openings, tiled roofs, and a light bake.

Everything is a triangle soup in numpy until `Mesh.finish`, which subdivides,
welds, bakes light into the vertices and writes a file for tools/pack.gd.

Vertex data: colour rgb + lamp light in alpha; uv = (sky light, sun bounce);
uv2 = (material kind, sway). Timber doesn't sway: there uv2.y is metres along
the grain and the kind carries metres across it, in tenths (3.05 = WOOD, 0.5 m).
"""
import gc
import json, math, struct
import numpy as np

PLAIN, PLASTER, STONE, WOOD, TILE, GROUND, WEED, METAL, GLOW, GLASS, COBBLE, CLOTH, ASHLAR, PAINT, DEAD, LAID = range(16)          # DEAD: timber the lake has had for years, silver and split. LAID: rope, three strands twisted; only tubes can be
GRAINED = WOOD, PAINT, DEAD, LAID


def courses(q, rows=9):
    """The laid stone of ASHLAR walls, 4 m square and then again: for each course its top and foot, and its stones (from, to, how proud, what tone), all 0 to 1."""
    ys = np.cumsum(np.r_[0, q.uniform(.7, 1.3, rows)]); ys /= ys[-1]
    for a, b in zip(ys, ys[1:]):
        k = q.integers(4, 7); xs = np.cumsum(np.r_[0, q.uniform(.6, 1.5, k)]); xs = xs / xs[-1]; off = q.random()
        yield a, b, [(c + off, d + off, q.uniform(.75, 1), q.random()) for c, d in zip(xs, xs[1:])]
SUN = np.array([-0.88, 0.27, 0.39]); SUN = SUN / np.linalg.norm(SUN)   # towards the sun

CREAM, ROSE, OCHRE, CHALK, SAGE, SKY = '#ecd8b2', '#dd9f86', '#e0ae5c', '#efe7d6', '#b3ba94', '#a9c0c4'
STN, STN2, DARK = '#c2b091', '#a3967f', '#5b5348'
WOODC, WOODD, WOODL = '#7c5a3e', '#523b2b', '#a88159'
BLUE, GREEN, MUST, PLUM = '#2e74a8', '#3f7562', '#c98f34', '#77506b'
TERRA, TERRA2, SLATE = '#c4613c', '#a84f35', '#5f6b74'
SILT, WEEDC, WEEDL = '#8a7f63', '#3f7350', '#86a04a'


def rgb(h):
    """'#rrggbb' (sRGB) to linear."""
    c = np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)]) / 255.0
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def rot(yaw=0.0, pitch=0.0, roll=0.0):
    """Degrees. Yaw about y, then pitch about x, then roll about z."""
    a, b, c = np.radians([yaw, pitch, roll])
    ry = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]])
    rx = np.array([[1, 0, 0], [0, math.cos(b), -math.sin(b)], [0, math.sin(b), math.cos(b)]])
    rz = np.array([[math.cos(c), -math.sin(c), 0], [math.sin(c), math.cos(c), 0], [0, 0, 1]])
    return ry @ rx @ rz


def norm(v):
    return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)


def bare(c):
    """Is this the colour of timber, or of paint on it? Linear rgb."""
    c = np.asarray(c, float).reshape(-1, 3).mean(0) ** (1 / 2.2)
    hi, lo = c.max(), c.min(); sat = (hi - lo) / max(hi, 1e-6)
    hue = 60 * (c[1] - c[2]) / max(hi - lo, 1e-6)
    return c[0] >= c[1] >= c[2] and 11 < hue < 36 and .12 < sat < .68 and not (hi > .84 and sat < .42)


# ---- smooth value noise, for wobble and colour ----
_rng = np.random.default_rng(7)
_lat = _rng.random((32, 32, 32))


def noise(p):
    p = np.asarray(p, float)
    i = np.floor(p).astype(int)
    f = p - i
    f = f * f * (3 - 2 * f)
    out = 0
    for dx in (0, 1):
        for dy in (0, 1):
            for dz in (0, 1):
                w = (f[..., 0] if dx else 1 - f[..., 0]) * (f[..., 1] if dy else 1 - f[..., 1]) * (f[..., 2] if dz else 1 - f[..., 2])
                out = out + w * _lat[(i[..., 0] + dx) & 31, (i[..., 1] + dy) & 31, (i[..., 2] + dz) & 31]
    return out


def fbm(p, n=3):
    return sum(noise(np.asarray(p) * 2 ** k + 17.3 * k) * 0.5 ** k for k in range(n)) / sum(0.5 ** k for k in range(n))


class Mesh:
    def __init__(self):
        self.P, self.N, self.C, self.K, self.S, self.G = [], [], [], [], [], []
        self.col = []          # collision triangles
        self.solid = True      # whether new shapes collide
        self.stack = [(np.eye(3), np.zeros(3))]
        self.proxy = []        # (piece index, piece): plain stand-ins that cast shadows and collide but aren't drawn
        self.tags = []         # (name, first piece, last piece + 1), for tools/check.py

    def tag(self, name):
        mesh = self
        class Ctx:
            def __enter__(s): s.i = len(mesh.P)
            def __exit__(s, *a): mesh.tags.append((name, s.i, len(mesh.P)))
        return Ctx()

    # ---- transform stack ----
    def at(self, pos=(0, 0, 0), yaw=0, pitch=0, roll=0, scale=1.0):
        mesh = self
        R0, t0 = self.stack[-1]
        R = R0 @ rot(yaw, pitch, roll) * scale
        t = t0 + R0 @ np.asarray(pos, float)

        class Ctx:
            def __enter__(s): mesh.stack.append((R, t)); return mesh
            def __exit__(s, *a): mesh.stack.pop()
        return Ctx()

    def point(self, p):
        R, t = self.stack[-1]
        return R @ np.asarray(p, float) + t

    def tris(self, P, N, color, kind=PLAIN, sway=0.0, solid=None, grain=None):
        """P, N: (n,3,3). Colour: '#hex', rgb, or (n,3,3). grain: metres (along, across), each (n,3)."""
        P = np.asarray(P, float).reshape(-1, 3, 3)
        if len(P) == 0: return
        R, t = self.stack[-1]
        N = np.asarray(N, float).reshape(-1, 3, 3)
        c = rgb(color) if isinstance(color, str) else np.asarray(color(np.asarray(P, float)) if callable(color) else color, float)
        G = np.zeros(P.shape[:2])
        if kind in GRAINED:
            if kind == WOOD and not bare(c): kind = PAINT
            n = len(self.P); c = c * (1 + .13 * math.sin(n * 2.39996)) * (1 + np.array([.03, 0, -.04]) * math.sin(n * 1.7))      # no two boards alike
            if grain is None:                     # it runs the long way, and shows its rings at the cut ends
                q = P.reshape(-1, 3); ax = int(np.argmax(np.ptp(q, 0))); e = np.eye(3)[ax]
                f = norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])); end = np.abs(f[:, ax]) > .8
                side = np.cross(f, e); side[end] = np.eye(3)[(ax + 1) % 3]; side = norm(side)
                mid = (q.max(0) + q.min(0)) / 2; u, v = np.eye(3)[(ax + 1) % 3], np.eye(3)[(ax + 2) % 3]; hu, hv = max(np.ptp(q @ u) / 2, 1e-6), max(np.ptp(q @ v) / 2, 1e-6)
                pu, pv = (P - mid) @ u, (P - mid) @ v; turn = np.broadcast_to(np.arctan2(f @ v, f @ u)[:, None] / (np.pi / 2), pu.shape); k = np.round(turn); slant = np.abs(turn - k) > .25          # a chamfer's points each belong to the side they touch
                k = np.where(slant, np.where(np.abs(pu) / hu >= np.abs(pv) / hv, np.where(pu > 0, 0, 2 * np.sign(turn)), np.sign(pv)), k)
                G = np.where(k == 0, -pv, np.where(np.abs(k) == 2, pv, k * pu)) - k * (hu + hv)          # it goes on round the corner, or the next side would be this one in a mirror
                G = np.where(end[:, None], ((P - mid) * side[:, None]).sum(2), G)
                sway = P[..., ax] - mid[ax]; sway[end] = ((P[end] - mid) * np.cross(e, side[end])[:, None]).sum(2)
                if kind == WOOD: c = np.broadcast_to(c, P.shape) * np.where(end, .74, 1)[:, None, None]
            else:
                sway, G = (np.broadcast_to(np.asarray(g, float), P.shape[:2]) for g in grain); end = sway[:, 0] > 900          # a maker says which of its faces are cut ends
                if end.any():
                    sway = np.where(end[:, None], sway - 1001, sway)
                    if kind == WOOD: c = np.broadcast_to(c, P.shape) * np.where(end, .74, 1)[:, None, None]
            rings = kind != PAINT and end.any(); cuts = np.clip(sway[end], -.95, .95) + 1001 + 2 * (n % 200) + 400 * (grain is not None) if rings else 0          # over a thousand: the shader draws rings, for this board's own tree. Another four hundred: the whole tree, its heart in the middle
            sway = sway + (n * .61803 % 1) * 40; G = np.clip(G, -4.5, 4.5) * .1
            if rings: sway[end] = cuts
        N = norm(N @ R.T)
        P = P @ R.T + t
        self.P.append(P); self.N.append(N)
        self.C.append(np.broadcast_to(c, P.shape).copy())
        self.K.append(np.full(len(P), kind, float))
        self.S.append(np.broadcast_to(np.asarray(sway, float), P.shape[:2]).copy()); self.G.append(G)
        if self.solid if solid is None else solid: self.col.append(P)

    def under(self, color):
        """The last piece is the boards under a roof's tiles: a puddle, which has no room for tiles, shows it in their colour and their light."""
        self.sheath = {**getattr(self, 'sheath', {}), len(self.P) - 1: rgb(color) if isinstance(color, str) else np.asarray(color, float)}

    def quad(self, a, b, c, d, color, kind=PLAIN, n=None, sway=(0, 0, 0, 0), solid=None):
        a, b, c, d = (np.asarray(v, float) for v in (a, b, c, d))
        if n is None: n = np.cross(b - a, d - a)
        P = np.array([[a, b, c], [a, c, d]])
        s = sway if np.ndim(sway) else (sway,) * 4
        self.tris(P, np.broadcast_to(n, P.shape), color, kind,
                  np.array([[s[0], s[1], s[2]], [s[0], s[2], s[3]]]), solid)

    # ---- solids ----
    def box(self, size, color, kind=PLAIN, bevel=0.03, pos=(0, 0, 0), taper=1.0, solid=None, fine=False):
        """A box with chamfered edges whose normals blend, so edges catch light."""
        h = np.asarray(size, float) / 2
        if not fine and (bevel <= 0.0125 or h.min() < 0.022):       # too small to see an edge: six plain faces
            c = np.array([[x, y, z] for x in (-1, 1) for y in (-1, 1) for z in (-1, 1)]) * h
            if taper != 1.0: c[c[:, 1] > 0] *= (taper, 1, taper)
            P, N = [], []
            for q, n in (((0, 1, 3, 2), (-1, 0, 0)), ((4, 6, 7, 5), (1, 0, 0)), ((0, 4, 5, 1), (0, -1, 0)), ((2, 3, 7, 6), (0, 1, 0)), ((0, 2, 6, 4), (0, 0, -1)), ((1, 5, 7, 3), (0, 0, 1))):
                P += [c[[q[0], q[1], q[2]]], c[[q[0], q[2], q[3]]]]; N += [[n] * 3] * 2
            self.tris(np.array(P) + np.asarray(pos, float), N, color, kind, 0, solid)
            return
        b = min(bevel, h.min() * 0.45)
        P, N, W = [], [], []
        sg = (-1, 1)
        def v(ax, s):          # corner s (3 signs) as seen from the face on axis ax
            p = h * s - b * np.asarray(s, float)
            p[ax] = h[ax] * s[ax]
            return p
        def face(ps, ns, worn=1):
            ps, ns = np.array(ps), np.array(ns)
            if np.dot(np.cross(ps[1] - ps[0], ps[2] - ps[0]), ns.sum(0)) < 0:
                ps, ns = ps[::-1], ns[::-1]
            for i in range(1, len(ps) - 1):
                P.append([ps[0], ps[i], ps[i + 1]]); N.append([ns[0], ns[i], ns[i + 1]]); W.append(worn)
        E = np.eye(3)
        for ax in range(3):
            u, w = (ax + 1) % 3, (ax + 2) % 3
            for s in sg:
                q = []
                for su, sw in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    c = [0, 0, 0]; c[ax], c[u], c[w] = s, su, sw
                    q.append(v(ax, c))
                face(q, [E[ax] * s] * 4, 0)
            for su in sg:                       # the four edges along `ax`
                for sw in sg:
                    a = [0, 0, 0]; a[u], a[w] = su, sw
                    lo, hi = list(a), list(a); lo[ax], hi[ax] = -1, 1
                    face([v(u, lo), v(u, hi), v(w, hi), v(w, lo)],
                         [E[u] * su, E[u] * su, E[w] * sw, E[w] * sw])
        for sx in sg:
            for sy in sg:
                for sz in sg:
                    c = [sx, sy, sz]
                    face([v(0, c), v(1, c), v(2, c)], [E[0] * sx, E[1] * sy, E[2] * sz])
        P, N = np.array(P), np.array(N)
        if taper != 1.0:
            k = 1 + (taper - 1) * (P[..., 1] / (2 * h[1]) + 0.5)
            P[..., 0] *= k; P[..., 2] *= k
        if kind in (WOOD, PAINT, STONE):              # edges are where hands and weather get at a thing
            c = rgb(color) if isinstance(color, str) else np.asarray(color, float)
            to = c * 1.12 if kind == STONE else c * 1.3 if bare(c) else c * .8 + .2 * rgb('#b99a72')
            color = np.where(np.array(W, bool)[:, None, None], to, c) * np.ones(P.shape)
        self.tris(P + np.asarray(pos, float), N, color, kind, 0, solid)

    def lathe(self, prof, color, kind=PLAIN, seg=12, cap=True, arc=360, solid=None, crease=40, flip=None):
        """Turn a profile [(r, y), ...] about the y axis. The inside of a bowl needs flip=False, its profile drawn from the rim down."""
        prof = np.asarray(prof, float)
        if flip is None: flip = ((prof[1:, 0] + prof[:-1, 0]) * np.diff(prof[:, 1])).sum() < -1e-9     # faces out whichever way it was drawn
        if flip: prof = prof[::-1]
        if seg >= 12 and arc == 360: seg = max(seg, min(40, math.ceil(math.pi / math.acos(1 - .0008 / max(np.abs(prof[:, 0]).max(), .002)))))          # round enough that no side of it is .8 mm out
        a = np.radians(np.linspace(0, arc, seg + 1))
        ring = np.stack([np.cos(a), np.zeros_like(a), np.sin(a)], 1)
        d = np.diff(prof, axis=0)
        sn = norm(np.stack([d[:, 1], -d[:, 0]], 1))     # outward normal per segment
        P, N, A = [], [], []
        for i in range(len(d)):
            def vn(j, k):
                if 0 <= k < len(d) and np.dot(sn[i], sn[k]) > math.cos(math.radians(crease)):
                    return norm(sn[i] + sn[k])
                return sn[i]
            n0, n1 = vn(i, i - 1), vn(i + 1, i + 1)
            for s in range(seg):
                q = [(prof[i], ring[s], n0), (prof[i + 1], ring[s], n1), (prof[i + 1], ring[s + 1], n1), (prof[i], ring[s + 1], n0)]
                pq = [r * p[0] + np.array([0, p[1], 0]) for p, r, _ in q]
                nq = [r * n[0] + np.array([0, n[1], 0]) for _, r, n in q]
                P += [[pq[0], pq[1], pq[2]], [pq[0], pq[2], pq[3]]]
                N += [[nq[0], nq[1], nq[2]], [nq[0], nq[2], nq[3]]]; A += [[a[s], a[s], a[s + 1]], [a[s], a[s + 1], a[s + 1]]]
        g = None
        if kind in GRAINED:
            P = np.array(P); g = P[..., 1].copy(), np.array(A) * prof[:, 0].max(); flat = np.repeat(np.abs(sn[:, 1]) > .8, 2 * seg); g[0][flat], g[1][flat] = P[flat][..., 0] + 1001 * (np.ptp(prof[:, 1]) > 3 * np.abs(prof[:, 0]).max()), P[flat][..., 2]          # across a flat face it runs straight, not out from the middle, and the end of something long is a cut one
        self.tris(P, N, color, kind, 0, solid, g)

    def tube(self, pts, r, color, kind=PLAIN, seg=8, solid=None, flat=1.0, sway=0.0):
        """Sweep a circle along points. `r` may be one radius or one a point."""
        pts = np.asarray(pts, float)
        r = np.broadcast_to(np.asarray(r, float), len(pts))
        t = norm(np.gradient(pts, axis=0))
        up = np.array([0, 1.0, 0]) if abs(t[0][1]) < 0.9 else np.array([1.0, 0, 0])
        x = norm(np.cross(up, t[0])); fr = [(x, np.cross(t[0], x))]
        for o, ti in zip(t, t[1:]):          # carried round each corner by the turn itself, so it never twists or folds
            w, c = np.cross(o, ti), max(o @ ti, -.999); x = x * c + np.cross(w, x) + w * (w @ x) / (1 + c); x = norm(x - ti * (x @ ti)); fr.append((x, np.cross(ti, x)))
        a = np.linspace(0, 2 * np.pi, seg + 1)
        V = np.array([[p + ri * (x * math.cos(q) + y * math.sin(q) * flat) for q in a] for p, ri, (x, y) in zip(pts, r, fr)])
        M = np.array([[x * math.cos(q) * flat + y * math.sin(q) for q in a] for (x, y) in fr])
        sw = np.broadcast_to(np.asarray(sway, float), len(pts))
        P, N, S, A, B = [], [], [], [], []; far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
        for i in range(len(pts) - 1):
            for s in range(seg):
                P += [[V[i, s], V[i, s + 1], V[i + 1, s + 1]], [V[i, s], V[i + 1, s + 1], V[i + 1, s]]]
                N += [[M[i, s], M[i, s + 1], M[i + 1, s + 1]], [M[i, s], M[i + 1, s + 1], M[i + 1, s]]]
                S += [[sw[i], sw[i], sw[i + 1]], [sw[i], sw[i + 1], sw[i + 1]]]
                A += [[far[i], far[i], far[i + 1]], [far[i], far[i + 1], far[i + 1]]]; B += [[a[s], a[s + 1], a[s + 1]], [a[s], a[s + 1], a[s]]]
        for e, sgn in ((0, -1), (len(pts) - 1, 1)):
            if r[e] > 1e-3:
                for s in range(seg):
                    tri = [pts[e], V[e, s], V[e, s + 1]] if sgn > 0 else [pts[e], V[e, s + 1], V[e, s]]
                    P.append(tri); N.append([t[e] * sgn] * 3); S.append([sw[e]] * 3); A.append([1001 + (o - pts[e]) @ fr[e][0] for o in tri] if kind != LAID else [0, .5 * r[e], .5 * r[e]]); B.append([(o - pts[e]) @ fr[e][1] / r.max() for o in tri] if kind != LAID else [0, a[s], a[s + 1]])
        self.tris(P, N, color, kind, np.array(S), solid, None if kind not in GRAINED else (np.array(A) / (10.5 * r.max()), (np.array(B) / (2 * np.pi) - .5) * 9) if kind == LAID else (np.array(A), np.array(B) * r.max()))          # rope counts in turns

    def ball(self, r, color, kind=PLAIN, pos=(0, 0, 0), squash=1.0, seg=12, rings=7, solid=None):
        a = np.linspace(-90, 90, rings + 1)
        prof = [(r * math.cos(math.radians(q)), r * squash * math.sin(math.radians(q))) for q in a]
        with self.at(pos):
            self.lathe(prof, color, kind, seg, solid=solid, crease=180)

    def grid(self, f, nu, nv, color, kind=PLAIN, two_sided=False, sway=None, solid=None, flat=False):
        """A surface from f(u, v) -> points, u and v arrays in 0..1. flat: one colour a cell."""
        u, v = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1), indexing='ij')
        V = f(u, v)
        du = np.gradient(V, axis=0); dv = np.gradient(V, axis=1)
        if nu > 2 and np.ptp(V[[0, -1]], axis=0).max() < 1e-6: du[0] = du[-1] = (V[1] - V[-2]) / 2          # it closes on itself: no seam in the light
        if nv > 2 and np.ptp(V[:, [0, -1]], axis=1).max() < 1e-6: dv[:, 0] = dv[:, -1] = (V[:, 1] - V[:, -2]) / 2
        M = norm(np.cross(du, dv))
        for e, i in ((0, 1), (-1, -2)):                                 # it comes to a point: which way that faces is up to its neighbours
            if nv > 1 and np.ptp(V[:, e], axis=0).max() < 1e-6: M[:, e] = norm(M[:-1, i].mean(0) + 1e-9)
            if nu > 1 and np.ptp(V[e], axis=0).max() < 1e-6: M[e] = norm(M[i, :-1].mean(0) + 1e-9)
        idx = [(slice(None, -1), slice(None, -1)), (slice(1, None), slice(None, -1)), (slice(1, None), slice(1, None)), (slice(None, -1), slice(1, None))]
        def pick(A): return [A[i].reshape(-1, *A.shape[2:]) for i in idx]
        p, n = pick(V), pick(M)
        s = pick(sway(u, v)) if sway else [np.zeros(len(p[0]))] * 4
        c = pick(color(V)) if callable(color) else None
        if flat: c = [c[0]] * 4
        def both(q): return np.concatenate([np.stack([q[0], q[1], q[2]], 1), np.stack([q[0], q[2], q[3]], 1)])
        cc = both(c) if c else color; g = None
        if kind in GRAINED:
            Lu, Lv = (np.linalg.norm(np.diff(V, axis=i), axis=2).sum(i).max() for i in (0, 1))
            g = [both(pick(x)) for x in ((u * Lu, (v - .5) * Lv) if Lu > Lv else (v * Lv, (u - .5) * Lu))]
        self.tris(both(p), both(n), cc, kind, both(s), solid, g)
        if two_sided:
            self.tris(both(p)[:, ::-1], -both(n)[:, ::-1], cc[:, ::-1] if c else cc, kind, both(s)[:, ::-1], False, g and [x[:, ::-1] for x in g])

    # ---- walls with openings ----
    def wall(self, w, h, holes, thick, outer, inner, kind=PLASTER, ikind=PLASTER, cap=True, solid=None, inset=0.0, bare=None, low=0.0):
        """A wall in the xy plane, x in 0..w, outside facing +z at z=0. `bare`: where its outside is left off, as something else will be the surface; `low`: how far up its inside is.
        holes: (x0, y0, x1, y1, arch) with arch = rise of a curved head."""
        heads = [o for o in holes if len(o) > 4 and o[4] > 0]          # cut the wall where a curved head's own corners come, or hairs of daylight show between the two
        xs = sorted({0.0, w, *[q for o in [*holes, *([bare] if bare else [])] for q in (o[0], o[2])], *[(o[0] + o[2]) / 2 for o in heads]})
        ys = sorted({0.0, h, *([low] if low else []), *[q for o in [*holes, *([bare] if bare else [])] for q in (o[1], o[3])], *[o[3] - o[4] for o in heads]})
        # inset: the inner face stops where the next wall begins, or its last corners are out in the daylight
        def inside(x, y): return any(o[0] < x < o[2] and o[1] < y < o[3] for o in holes)
        for x0, x1 in zip(xs, xs[1:]):
            for y0, y1 in zip(ys, ys[1:]):
                if inside((x0 + x1) / 2, (y0 + y1) / 2): continue
                if not (bare and bare[0] < (x0 + x1) / 2 < bare[2] and bare[1] < (y0 + y1) / 2 < bare[3]): self.quad((x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0), outer, kind, (0, 0, 1), solid=solid)
                e = max(inset - .012, 0); a0, a1 = max(x0, e), min(x1, w - e)
                if a1 > a0 and y1 > low: self.quad((a1, y0, -thick), (a0, y0, -thick), (a0, y1, -thick), (a1, y1, -thick), inner, ikind, (0, 0, -1), solid=solid)
        for o in holes:
            x0, y0, x1, y1 = o[:4]; arch = o[4] if len(o) > 4 else 0
            t = thick
            ys_ = y1 - max(arch, 0); across, up = [x for x in xs if x0 <= x <= x1], [y for y in ys if y0 <= y <= ys_]          # cut where the wall round it is cut, or it opens there when the house is bent
            for a, b in zip(across, across[1:]):
                if y0 > 0: self.quad((a, y0, 0), (b, y0, 0), (b, y0, -t), (a, y0, -t), inner, kind, (0, 1, 0), solid=solid)
                if arch <= 0: self.quad((a, y1, -t), (b, y1, -t), (b, y1, 0), (a, y1, 0), inner, kind, (0, -1, 0), solid=solid)
            for a, b in zip(up, up[1:]): self.quad((x0, a, -t), (x0, b, -t), (x0, b, 0), (x0, a, 0), inner, kind, (1, 0, 0), solid=solid); self.quad((x1, a, 0), (x1, b, 0), (x1, b, -t), (x1, a, -t), inner, kind, (-1, 0, 0), solid=solid)
            if arch <= 0: pass
            else:                                # fill the corners above a curved head
                n = 14
                cx, rx = (x0 + x1) / 2, (x1 - x0) / 2
                q = np.linspace(math.pi, 0, n + 1)
                X, Y = cx + rx * np.cos(q), y1 - arch + arch * np.sin(q)
                for c, A in ((x0, range(n // 2 + 1)), (x1, range(n, n // 2 - 1, -1))):          # each corner a fan, which takes every cut the wall round it has
                    A = [(X[i], Y[i]) for i in A]; A[0], A[-1] = (c, y1 - arch), (cx, y1); side = [(c, y) for y in ys if y1 - arch < y < y1]; top = sorted([(x, y1) for x in xs if min(c, cx) < x < max(c, cx)], reverse=c > cx)
                    fan = [(p, r, o_) for o_, L in ((A[1], [A[0], *side, (c, y1)]), ((c, y1), A[1:-1]), (A[-2], [(c, y1), *top, A[-1]])) for p, r in zip(L, L[1:])]
                    for z, nz, col, k in ((0, 1, outer, kind), (-t, -1, inner, ikind)): self.tris([[(*p, z) for p in f] for f in fan], [[(0, 0, nz)] * 3] * len(fan), col, k, 0, solid)
                for i in range(n):
                    a, b = (X[i], Y[i]), (X[i + 1], Y[i + 1])
                    na = np.array([-math.cos(q[i]) / rx, -math.sin(q[i]) / arch, 0]); nb = np.array([-math.cos(q[i + 1]) / rx, -math.sin(q[i + 1]) / arch, 0])
                    P = [[(a[0], a[1], -t), (b[0], b[1], -t), (b[0], b[1], 0)], [(a[0], a[1], -t), (b[0], b[1], 0), (a[0], a[1], 0)]]
                    self.tris(P, [[na, nb, nb], [na, nb, na]], inner, kind, 0, solid)
        if cap:
            for x0, x1 in zip(xs, xs[1:]): self.quad((x0, h, 0), (x1, h, 0), (x1, h, -thick), (x0, h, -thick), outer, kind, (0, 1, 0), solid=solid)          # in the wall's own colour, so that it is cut up and bent as the wall is
        self.quad((0, 0, -thick), (0, 0, 0), (0, h, 0), (0, h, -thick), outer, kind, (-1, 0, 0), solid=solid)
        self.quad((w, 0, 0), (w, 0, -thick), (w, h, -thick), (w, h, 0), outer, kind, (1, 0, 0), solid=solid)

    def barrels(self, a, b, out, up, color, rng, r=.115, row=.40, arc=(-40, 125), var=.14, close=True, skip=(), under=False):
        """A row of half-round tiles from a up to b, each lapping over the one before: along a ridge, or closing the edge of a gable.
        `out` and `up` are across the row; the arc is in degrees from `out` towards `up`."""
        a, b = np.asarray(a, float), np.asarray(b, float); L = np.linalg.norm(b - a); k = max(1, round(L / row)); t = (b - a) / L; base = rgb(color) if isinstance(color, str) else color
        th = np.radians(np.linspace(arc[0], arc[1], 7)); D = np.cos(th)[:, None] * out + np.sin(th)[:, None] * up; P, N, C = [], [], []
        for i in range(k):
            if i in skip: continue
            p0, p1 = a + t * (L * i / k - .045 + rng.normal(0, .008) * (i > 0)), a + t * (L * (i + 1) / k); lift = rng.normal(0, .004) * (i > 0 or not close); R0, R1 = p0 + D * (r + .008) + up * lift, p1 + D * (r - .014); I0 = p0 + D * (r - .012) + up * lift
            tint = base * (1 + rng.normal(0, var)) * (1 + np.array([.05, 0, -.05]) * rng.normal())
            for j in range(6):
                P += [[R0[j], R0[j + 1], R1[j + 1]], [R0[j], R1[j + 1], R1[j]], [I0[j], I0[j + 1], R0[j + 1]], [I0[j], R0[j + 1], R0[j]]]; N += [[D[j], D[j + 1], D[j + 1]], [D[j], D[j + 1], D[j]]] + [[-t] * 3] * 2; C += [[tint] * 3] * 2 + [[tint * .7] * 3] * 2
            if under: q = R0[0], R1[0], R1[6], R0[6]; P += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]; N += [[-D[3]] * 3] * 2; C += [[tint * .5] * 3] * 2      # seen from below, hanging over a gable
        self.tris(P, N, np.array(C), TILE, 0, False)
        if close:                                       # mortar in the open ends
            for p, s, q in ((a - t * .041, -1, .003), (b - t * .01, 1, .017)):          # flush with the first tile's lip: set back, you'd see sky between the two
                e = p + D * (r - q); self.tris([[p, e[j], e[(j + 1) % 7]] for j in range(7)], [[t * s] * 3] * 7,          # (the seventh: more than half a circle leaves a sliver under its middle)
                    '#b9a98c', PLASTER, 0, False)

    def tiles(self, a, b, c, d, color, rng, pitch=0.30, row=0.42, holes=(), var=0.16, verge=True):
        """Barrel tiles over the slope a-b (eave) to d-c (ridge). Each tile is a
        separate curved piece with its own tint, tilt and slip."""
        a, b, c, d = (np.asarray(v, float) for v in (a, b, c, d))
        L = np.linalg.norm(b - a); H = np.linalg.norm(d - a)
        n = norm(np.cross(b - a, d - a)); up = norm(d - a)
        nu, nv = max(1, round(L / pitch)), max(1, round(H / row))
        base = rgb(color) if isinstance(color, str) else color
        q = np.sin(np.linspace(-1, 1, 6) * 1.42) / math.sin(1.42)
        P, N, C, M, Q, QN = [], [], [], [], [], []; hh = min(1, pitch / .30)          # smaller tiles stand lower
        for j in range(nv):
            for i in range(nu):
                u, v = (i + .5) / nu, (j + .5) / nv
                if any((u - hu) ** 2 * (L / H) ** 2 + (v - hv) ** 2 < hr ** 2 * (0.8 + 0.4 * rng.random()) for hu, hv, hr in holes): continue
                e0, e1 = a + (b - a) * u, d + (c - d) * u
                side = (b - a) / L
                w = pitch * 0.56
                slip = rng.normal(0, 0.012); tilt = float(np.clip(rng.normal(0, 0.02), -.013, .013)) * hh          # no further, or two of them lean apart and there's a black slit into the roof
                p0 = e0 + (e1 - e0) * (j / nv) - up * (0.05 + slip); p1 = e0 + (e1 - e0) * ((j + 1) / nv) - up * slip
                lift0, lift1 = 0.055 * hh + abs(slip), 0.012
                tint = base * (1 + rng.normal(0, var)) * (1 + np.array([0.05, 0, -0.05]) * rng.normal())
                r0 = [p0 + side * (w * x + tilt * 0) + n * (lift0 + 0.075 * hh * math.sqrt(max(0, 1 - x * x * 0.92))) for x in q]
                r1 = [p1 + side * (w * 0.97 * x + tilt) + n * (lift1 + 0.06 * hh * math.sqrt(max(0, 1 - x * x * 0.92))) for x in q]
                nn = [norm(n * math.sqrt(max(0.05, 1 - x * x)) + side * x * 0.9) for x in q]
                if j == 0 and H > .5:                   # the mouths along the eave are stopped with mortar, or you see sky through them
                    top = [x + up * max(.006, slip + .003) - n * .002 for x in r0]; foot = [x - n * ((x - e0) @ n + .03) for x in top]
                    for k in range(5): M += [[foot[k], foot[k + 1], top[k + 1]], [foot[k], top[k + 1], top[k]]]; Q += [[r0[k], r0[k + 1], top[k + 1]], [r0[k], top[k + 1], top[k]]]; QN += [[-nn[k]] * 3] * 2          # and right out to the tile, whose lip is no thicker than paper where it stands steep
                if any((u - hu) ** 2 * (L / H) ** 2 + (v - hv) ** 2 < (hr * 1.1 + .6 / H) ** 2 for hu, hv, hr in holes):          # beside a hole you see their undersides
                    for k in range(5): P += [[r0[k] - n * .012, r0[k + 1] - n * .012, r1[k + 1] - n * .012], [r0[k] - n * .012, r1[k + 1] - n * .012, r1[k] - n * .012]]; N += [[-nn[k]] * 3] * 2; C += [[tint * .45] * 3] * 2
                for k in range(5):
                    P += [[r0[k], r0[k + 1], r1[k + 1]], [r0[k], r1[k + 1], r1[k]]]
                    N += [[nn[k], nn[k + 1], nn[k + 1]], [nn[k], nn[k + 1], nn[k]]]
                    C += [[tint] * 3] * 2
                    t_ = n * (.05 if j else .022); lip = [r0[k] - t_, r0[k + 1] - t_]          # deep enough to close on the tile below; along the eave, as thick as a tile
                    P += [[lip[0], lip[1], r0[k + 1]], [lip[0], r0[k + 1], r0[k]]]; N += [[-up] * 3] * 2; C += [[tint * 0.7] * 3] * 2
        if M: self.tris(M + Q, [[-up] * 3] * len(M) + QN, '#a8957a', PLASTER, 0, False)
        self.tris(P, N, np.array(C), TILE, 0, False)
        if H > .5:                                      # along the eave the lower tiles show their edge, and their undersides
            k = max(1, round(L / .7)); hi, lo = n * (.034 * pitch / .3), n * -.03; t = base * .62          # in short lengths, for roofs that sag
            for i in range(k):
                f, g = (a + (b - a) * (x / k) - up * .056 for x in (i, i + 1))
                for q, m_ in (((f + lo, g + lo, g + hi, f + hi), -up), ((g + lo, f + lo, f + lo + up * .34, g + lo + up * .34), -n)): self.quad(*q, t, TILE, m_, solid=False)
        if verge and pitch < .4 and abs(np.linalg.norm(c - d) - L) < .02 and H > .8:          # the open edge over a gable
            own = np.random.default_rng(int(abs(a.sum() + 7 * d.sum()) * 1000)); k = max(1, round(H / .40))
            for e, s, hu in ((a, -1, 0), (b, 1, 1)):
                gone = [i for i in range(k) if any((hu - h0) ** 2 * (L / H) ** 2 + ((i + .5) / k - hv) ** 2 < hr ** 2 for h0, hv, hr in holes)]
                self.barrels(e - n * .012, e + (d - a) - n * .012, side * s, n, base, own, pitch * .35, arc=(-48, 143), var=var, skip=gone, under=True)
                for i in range(k):                      # bedded in mortar: from below you'd see the sky between them and the board
                    if i not in gone: p, q = (e + (d - a) * (x / k) - n * .080 for x in (i, i + 1)); o = side * s; self.quad(p - o * .03, q - o * .03, q + o * pitch * .225, p + o * pitch * .225, '#8d8069', STONE, -n, solid=False)
        if holes:                                    # boards under the tiles, with the same holes
            k, l = max(4, round(L / .8)), max(4, round(H / .8))
            for i in range(k):
                for j in range(l):
                    if any(((i + .5) / k - hu) ** 2 * (L / H) ** 2 + ((j + .5) / l - hv) ** 2 < hr ** 2 for hu, hv, hr in holes): continue
                    q = [a + (b - a) * u + (d - a) * v - n * .02 for u, v in ((i / k, j / l), ((i + 1) / k, j / l), ((i + 1) / k, (j + 1) / l), (i / k, (j + 1) / l))]
                    self.quad(*q, base * .7, WOOD, n, solid=False); self.under(base); self.quad(*(x - n * .03 for x in q[::-1]), '#7c5a3e', WOOD, -n, solid=False)

    # ---- shaping ----
    def refine(self, start, limit, skip=None):
        """Cut long faces up, from piece `start` on, so that bending them later gives a curve and not a chord. limit: kind -> metres, or None. skip: a colour nobody will look at closely."""
        for i in range(start, len(self.P)):
            P = self.P[i]; lim = limit(self.K[i][0]) if len(P) else None
            if lim and skip is not None and np.abs(self.C[i][0, 0] - rgb(skip)).max() < 1e-3: continue
            if not lim or np.linalg.norm(P - np.roll(P, 1, 1), axis=2).max() <= lim: continue
            A = np.concatenate([self.N[i], self.C[i], self.S[i][..., None], self.G[i][..., None], np.broadcast_to(np.asarray(self.K[i], float)[:, None, None], (len(P), 3, 1))], 2); P, A = subdivide(P, A, lambda q: np.full(q.shape[:2], lim))
            self.P[i], self.N[i], self.C[i], self.S[i], self.G[i], self.K[i] = P, A[..., :3], A[..., 3:6], A[..., 6], A[..., 7], np.round(A[:, 0, 8])

    def warp(self, fn, start=0):
        """Displace everything added since soup index `start` by fn(points)."""
        for i in range(start, len(self.P)):
            s = self.P[i].shape
            self.P[i] = fn(self.P[i].reshape(-1, 3)).reshape(s)
        for i, q in self.proxy:
            if i >= start: q[0] = fn(q[0].reshape(-1, 3)).reshape(q[0].shape)

    def bent(self, fn, start=0):
        """As warp, but fn works in local space, and the light follows the new shape."""
        R, t = self.stack[-1]; k = R[:, 0] @ R[:, 0]; to = lambda p: fn((p - t) @ R / k) @ R.T + t
        for i in range(start, len(self.P)):
            p, n = self.P[i].reshape(-1, 3), self.N[i].reshape(-1, 3); a = np.cross(n, np.where(np.abs(n[:, :1]) < .8, (1., 0, 0), (0, 1., 0))); b = np.cross(n, a); q = to(p); e = 1e-4
            self.P[i] = q.reshape(self.P[i].shape); self.N[i] = norm(np.cross(to(p + a * e) - q, to(p + b * e) - q)).reshape(self.N[i].shape)
        for i, q in self.proxy:
            if i >= start: q[0] = to(q[0].reshape(-1, 3)).reshape(q[0].shape)

    def woven(self, start=0, by=.15):
        """All the cloth since piece `start` shows its threads up close: .15 linen, .3 sacking and canvas."""
        for i in range(start, len(self.P)):
            if len(self.P[i]): self.G[i] = self.G[i] + np.where((np.broadcast_to(self.K[i], len(self.P[i])) == CLOTH)[:, None] & (self.G[i] == 0), by, 0)

    def add(self, other):
        for k in 'PNCKSG': getattr(self, k).extend(getattr(other, k))
        self.col.extend(other.col)

    def soup(self):
        return [np.concatenate(x) for x in (self.P, self.N, self.C, self.K, self.S, self.G)]


def subdivide(P, A, limit):
    """Split edges longer than limit(midpoint). Crack-free: the rule only looks at the edge."""
    for _ in range(9):
        e = np.stack([P[:, [1, 2, 0]] - P], 0)[0]
        mid = (P + P[:, [1, 2, 0]]) / 2
        long = np.linalg.norm(e, axis=2) > limit(mid)
        if not long.any(): break
        code = long @ np.array([1, 2, 4])
        X = np.concatenate([P, A], 2); del P, A, e, mid, long
        out = [X[code == 0]]; X, code = X[code > 0], code[code > 0]          # only what's cut needs its middles
        M = (X + X[:, [1, 2, 0]]) / 2
        def tri(m, *v):
            s = [X[m, i] if i < 3 else M[m, i - 3] for i in v]
            out.append(np.stack(s, 1))
        for k in range(3):                      # corners a,b,c; midpoints 3=ab 4=bc 5=ca
            a, b, c = k, (k + 1) % 3, (k + 2) % 3
            ab, bc, ca = 3 + a, 3 + b, 3 + c
            m = code == (1 << k)
            tri(m, a, ab, c); tri(m, ab, b, c)
            m = code == ((1 << k) | (1 << b))
            tri(m, ab, b, bc); tri(m, a, ab, bc); tri(m, a, bc, c)
        m = code == 7
        tri(m, 0, 3, 5); tri(m, 3, 1, 4); tri(m, 5, 4, 2); tri(m, 3, 4, 5)
        X = np.concatenate(out); del out, M
        P, A = X[..., :3].copy(), X[..., 3:].copy()
    return P, A


def _fib(n):
    i = np.arange(n) + 0.5
    r = np.sqrt(i / n); a = np.pi * (1 + 5 ** 0.5) * i
    return np.stack([r * np.cos(a), r * np.sin(a), np.sqrt(1 - i / n)], 1)     # cosine-weighted


class Glow:
    """How bright every surface is, by 0.8 m cell and by which of six ways it faces, so light can
    bounce more than once. Two sides of a wall face opposite ways, so nothing leaks through."""
    CELL = .8
    def __init__(self, lo, E): self.lo, self.E = np.asarray(lo, float), E

    @staticmethod
    def cells(lo, shape, p, n):
        i = np.clip(((p - lo) / Glow.CELL).astype(np.int64), 0, np.array(shape[:3]) - 1); ax = np.abs(n).argmax(1); s = n[np.arange(len(n)), ax] > 0
        return ((i[:, 0] * shape[1] + i[:, 1]) * shape[2] + i[:, 2]) * 6 + ax * 2 + s

    def at(self, p, n): return self.E.reshape(-1, 3)[self.cells(self.lo, self.E.shape, p, n)]

    @staticmethod
    def build(lo, hi, p, n, direct, hits, albedo, rays, times=5):
        """direct: (N,3) first light; hits: (N,rays) cell each ray lands in or -1; albedo likewise."""
        shape = (*np.ceil((np.asarray(hi) - lo) / Glow.CELL).astype(int), 6, 3); m = int(np.prod(shape[:4])); own = Glow.cells(np.asarray(lo, float), shape, p, n); cnt = np.bincount(own, minlength=m)
        def spread(v):
            E = np.stack([np.bincount(own, v[:, k], minlength=m) for k in range(3)], 1) / np.maximum(cnt, 1)[:, None]; E = E.reshape(shape); w = (cnt > 0).reshape(shape[:4]).astype(float)
            for _ in range(2):                                # cells no sample fell in take after their neighbours
                a, b = np.zeros_like(E), np.zeros_like(w)
                for ax in range(3):
                    for s in (-1, 1): a += np.roll(E * w[..., None], s, ax); b += np.roll(w, s, ax)
                E = np.where((w == 0)[..., None], a / np.maximum(b, 1)[..., None], E); w = np.where(w == 0, (b > 0) * 1.0, w)
            return E.reshape(-1, 3)
        E = spread(direct)
        for _ in range(times): E = spread(direct + (np.where(hits >= 0, albedo, 0)[..., None] * E[np.maximum(hits, 0)]).sum(1) / rays)
        return Glow(lo, E.reshape(shape).astype(np.float32))


class Scene:
    """Occluders for the bake."""
    off = .025                                               # how far off the surface rays start: less for things you hold
    def __init__(self, P, C, lamps=(), glow=None):
        from embreex import rtcore_scene as rs
        from embreex.mesh_construction import TriangleMesh
        self.P = P.astype(np.float32)
        self.s = rs.EmbreeScene(); TriangleMesh(self.s, self.P)
        self.n = norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])).astype(np.float32)
        self.a = C.mean(1).astype(np.float32) if C is not None else np.full((len(P), 3), 0.4)
        self.lamps, self.glow = lamps, glow; self.re = np.clip(.18 + .72 * self.a.mean(1), 0, .85)      # how much a surface hands on

    def bake(self, p, n, rays=96, reach=40.0, cells=None):
        if len(p) > 300000:                                 # a part at a time, for the memory's sake
            q = []; bad = []
            for i in range(0, len(p), 250000): q.append(self.bake(p[i:i + 250000], n[i:i + 250000], rays, reach, cells)); bad.append(self.bad)
            self.bad = np.concatenate(bad); return tuple(np.concatenate(c) for c in zip(*q))
        """Per point: sky light, sunlight off other things, lamp light. self.bad: points buried inside something.
        cells: (lo, shape) to also return where each ray landed, for Glow.build."""
        D = _fib(rays)
        t = norm(np.cross(n, np.where(np.abs(n[:, 1:2]) < 0.9, [[0, 1.0, 0]], [[1.0, 0, 0]])))
        b = np.cross(n, t)
        sky = np.zeros(len(p)); bounce = np.zeros(len(p)); extra = np.zeros(len(p)); back = np.zeros(len(p)); land = np.full((len(p), rays), -1, np.int32); alb = np.zeros((len(p), rays), np.float32)
        o = p + n * self.off
        for j, d in enumerate(D):
            w = (t * d[0] + b * d[1] + n * d[2]).astype(np.float32)
            r = self.s.run(o.astype(np.float32), w, output=1, dists=np.full(len(p), reach, np.float32))
            hit = r['primID'] >= 0
            sky += np.where(hit, 0, 0.55 + 0.45 * np.clip(w[:, 1] * 1.5 + 0.25, 0, 1))
            if hit.any():
                pid = r['primID'][hit]
                hn = self.n[pid]; back[hit] += (hn * w[hit]).sum(1) > 0; hn = hn * np.sign(-(hn * w[hit]).sum(1, keepdims=True))
                hp = o[hit] + w[hit] * r['tfar'][hit][:, None] + hn * 0.03
                if self.glow is not None: e = self.glow.at(hp, hn) * self.re[pid][:, None]; sky[hit] += e[:, 0]; bounce[hit] += e[:, 1]; extra[hit] += e[:, 2]
                if cells: land[hit, j] = Glow.cells(cells[0], cells[1], hp, hn); alb[hit, j] = self.re[pid]
                c = np.clip(hn @ SUN, 0, 1)
                lit = c > 0
                if lit.any():
                    occ = self.s.run(hp[lit].astype(np.float32), np.broadcast_to(SUN, (lit.sum(), 3)).astype(np.float32), query='OCCLUDED')
                    v = np.zeros(len(pid)); v[lit] = np.where(np.asarray(occ) >= 0, 0, c[lit])
                    bounce[hit] += v * self.a[pid].mean(1) * 2.0
        sky /= rays; bounce /= rays; self.bad = back > rays * .28
        lamp = extra / rays
        for (lp, power) in self.lamps:
            v = np.asarray(lp) - o; d = np.linalg.norm(v, axis=1)
            m = d < 14
            if not m.any(): continue
            vm = v[m] / d[m][:, None]; c = np.clip((n[m] * vm).sum(1) * 0.8 + 0.2, 0, 1)
            seen = np.zeros(m.sum())                            # a lamp has a size, so its shadows have soft edges
            for q in ((0, 0, 0), (.3, 0, 0), (-.3, 0, 0), (0, 0, .3), (0, 0, -.3), (.2, -.2, .2), (-.2, -.2, -.2), (0, -.35, 0)):
                w = v[m] + q; e = np.linalg.norm(w, axis=1)
                seen += np.asarray(self.s.run(o[m].astype(np.float32), (w / e[:, None]).astype(np.float32), query='OCCLUDED', dists=np.maximum(e - 0.25, 0.01).astype(np.float32))) < 0
            lamp[m] += seen / 8 * c * power / (0.6 + d[m] ** 2) * np.clip(1 - d[m] / 14, 0, 1)
        return (sky, bounce, lamp, land, alb) if cells else (sky, bounce, lamp)


def finish(mesh, scene, limit=1.2, rays=96, weld=1e-3, soft=0, calm=None, step=.03, fill=False):
    P, N, C, K, S, G = mesh.soup()
    A = np.concatenate([N, C, (K[:, None] + G)[..., None], S[..., None]], 2, dtype=np.float32); P = P.astype(np.float32); del N, C, K, S, G
    lim = limit if callable(limit) else (lambda m: np.full(m.shape[:2], limit))
    P, A = subdivide(P, A, lim); gc.collect()
    fn = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])
    ok = np.linalg.norm(fn, axis=1) > 1e-9
    P, A, fn = P[ok], A[ok], fn[ok]
    back = (fn * A[..., :3].sum(1)).sum(1) < 0            # wind every face to match its normals
    P[back] = P[back][:, ::-1]; A[back] = A[back][:, ::-1]
    flat = np.concatenate([P, A], 2).reshape(-1, 11)
    cen = np.repeat(P.mean(1), 3, 0)
    del A, fn; per = [1 / weld] * 3 + [40] * 3 + [250] * 3 + [200, 50]
    mix = np.zeros(len(flat), np.uint64)                   # the row boiled down to one number, or sorting eleven of them takes gigabytes
    for i, k in enumerate(per): mix ^= np.round(flat[:, i].astype(np.float64) * k).astype(np.int64).astype(np.uint64); mix *= np.uint64(0x9E3779B97F4A7C15); mix ^= mix >> np.uint64(29)
    _, first, inv = np.unique(mix, return_index=True, return_inverse=True); inv = inv.reshape(-1); del mix
    order = np.argsort(first); rank = np.empty_like(order); rank[order] = np.arange(len(order)); first, inv = first[order], rank[inv]
    v = flat[first].astype(np.float64); del flat
    cnt = np.bincount(inv).astype(float)
    mid = np.stack([np.bincount(inv, cen[:, i]) / cnt for i in range(3)], 1)
    n = norm(v[:, 3:6])
    off = mid - v[:, :3]; off -= n * (off * n).sum(1, keepdims=True)
    p = v[:, :3] + off * np.minimum(1, step / np.maximum(np.linalg.norm(off, axis=1, keepdims=True), 1e-4))   # just inside the face, not on the seam
    sky, bounce, lamp = scene.bake(p, n, rays); bad = scene.bad
    dim = np.flatnonzero((sky + bounce < .34) & ~bad) if soft else []         # where little light gets in, look harder for it: a few rays make blotches
    if len(dim): more = scene.bake(p[dim], n[dim], 160); sky[dim], bounce[dim] = more[:2]; scene.bad = bad
    if (soft or fill) and bad.any() and not bad.all():              # a corner that ends inside another thing takes its light from the nearest one that doesn't
        from scipy.spatial import cKDTree
        ok_, kd = np.flatnonzero(~bad), np.floor(v[:, 9] + .5); d, j = cKDTree(np.concatenate([p, n * .7], 1)[ok_]).query(np.concatenate([p, n * .7], 1)[bad], min(32, len(ok_)), distance_upper_bound=1.6); d, j = d.reshape(bad.sum(), -1), j.reshape(bad.sum(), -1); ok = np.isfinite(d); j_ = ok_[np.where(ok, j, 0)]
        same = ok & (kd[j_] == kd[bad][:, None]) & (np.abs(((p[j_] - p[bad][:, None]) * n[bad][:, None]).sum(2)) < .06)      # from its own face if it can, not from some stone out in the daylight
        near4 = ok & (np.arange(ok.shape[1]) < 4); ok = np.where(same.any(1, keepdims=True), same & (np.cumsum(same, 1) <= 4), near4); w = ok / np.maximum(np.where(ok, d, 1), .02); w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
        for a in (sky, bounce, lamp): g = a[~bad]; new = (g[np.where(ok, j, 0)] * w).sum(1); a[bad] = np.where(ok.any(1), new, a[bad])
    if soft and len(p) > 12:                              # one point far brighter than all the others on its face has found a crack to look out through
        from scipy.spatial import cKDTree
        kd = np.floor(v[:, 9] + .5); _, j = cKDTree(np.concatenate([p, n * 3.0, kd[:, None] * 5], 1)).query(np.concatenate([p, n * 3.0, kd[:, None] * 5], 1), 9, distance_upper_bound=.75, workers=1); ok = (j < len(p)) & (j != np.arange(len(p))[:, None]); j = np.where(ok, j, 0); ok &= np.abs(((p[j] - p[:, None]) * n[:, None]).sum(2)) < .05
        for a in (sky, bounce): top = np.sort(np.where(ok, a[j], -1), 1)[:, -2]; g = ok.sum(1) >= 4; a[g] = np.minimum(a[g], top[g] * 1.5 + .025)
    if fill:                                              # and one far darker than the ground round it has something standing on it: the street isn't black a stride away
        from scipy.spatial import cKDTree
        d, j = cKDTree(p).query(p, 24, distance_upper_bound=1.75, workers=1); ok = (j < len(p)) & (d > .05); j = np.where(ok, j, 0); ok &= np.abs(((p[j] - p[:, None]) * n[:, None]).sum(2)) < .25; some = ok.sum(1) >= 4
        for a in (sky, bounce): mid_ = np.nanmedian(np.where(ok[some], a[j[some]], np.nan), 1); a[some] = np.maximum(a[some], mid_ * .62)
    if soft:                                              # share light with neighbours on the same face, so boards don't each keep their own
        from scipy.spatial import cKDTree
        q = np.concatenate([p / soft, n * 3.0], 1); _, j = cKDTree(q).query(q, 24, distance_upper_bound=1.0, workers=1); ok = j < len(q); j = np.where(ok, j, 0)
        kd = np.floor(v[:, 9] + .5); flat_ = (np.abs(((p[j] - p[:, None]) * n[:, None]).sum(2)) < .05) & (kd[j] == kd[:, None]); w = (ok & flat_) * 1.0; w /= np.maximum(w.sum(1, keepdims=True), 1e-9)
        sky, bounce, lamp = ((a[j] * w).sum(1) for a in (sky, bounce, lamp))
    idx = inv.reshape(-1, 3)
    if calm is not None and (w := np.flatnonzero(calm(v[:, :3], n, v[:, 9]))).size > 12:          # a wall indoors: light comes in soft there, so each point takes the mean of what's round it on the same wall, as far as it can see
        from scipy.spatial import cKDTree
        big = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1); size = np.bincount(inv, np.repeat(big, 3), len(v))[w]; q = v[w, :3]; m_ = n[w]
        d, j = cKDTree(np.concatenate([q, m_ * 6], 1)).query(np.concatenate([q, m_ * 6], 1), 64, distance_upper_bound=1.15, workers=1); ok = j < len(w); j = np.where(ok, j, 0); ok &= np.abs(((q[j] - q[:, None]) * m_[:, None]).sum(2)) < .05
        a_, b_ = np.nonzero(ok); to = q[j[a_, b_]] - q[a_]; far = np.linalg.norm(to, axis=1); far[far == 0] = 1; ok[a_, b_] = scene.s.run((q[a_] + m_[a_] * .06).astype(np.float32), (to / far[:, None]).astype(np.float32), query='OCCLUDED', dists=far.astype(np.float32)) < 0; ok[d == 0] = True
        g = ok * np.exp(-(np.where(ok, d, 9) / .55) ** 2) * (size[j] + 1e-4); g /= g.sum(1, keepdims=True); sky[w], bounce[w] = ((a[w][j] * g).sum(1) for a in (sky, bounce))
    return dict(p=v[:, :3], n=n, c=np.clip(v[:, 6:9], 0, 1), k=v[:, 9], s=v[:, 10], sky=sky, bounce=bounce, lamp=np.clip(lamp, 0, 1), i=idx[:, ::-1])


def write(path, parts, meta=None):
    """parts: name -> finish() dict. One file: json header, then raw arrays."""
    head, blob, at = {'meta': meta or {}, 'parts': {}}, [], 0
    for name, m in parts.items():
        d = m
        arr = dict(p=d['p'].astype('<f4'), n=d['n'].astype('<f4'),
                   c=np.concatenate([d['c'], d['lamp'][:, None]], 1).astype('<f4'),
                   uv=np.stack([d['sky'], d['bounce']], 1).astype('<f4'),
                   uv2=np.stack([d['k'], d['s']], 1).astype('<f4'),
                   i=d['i'].astype('<i4'))
        if 'col' in d: arr['col'] = d['col'].astype('<f4')
        if 'bones' in d: arr['bi'], arr['bw'] = d['bones'][0].astype('<i4'), d['bones'][1].astype('<f4')
        for l, (_, i) in enumerate(d.get('lods', ())): arr[f'l{l}'] = i.astype('<i4')
        h = {'errs': [float(e) for e, _ in d['lods']]} if 'lods' in d else {}
        for k, a in arr.items():
            b = a.tobytes(); h[k] = [at, len(b)]; at += len(b); blob.append(b)
        head['parts'][name] = h
    j = json.dumps(head).encode()
    with open(path, 'wb') as f:
        f.write(struct.pack('<I', len(j))); f.write(j); f.writelines(blob)
