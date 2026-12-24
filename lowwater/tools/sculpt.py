"""Shapes that are easier to describe as a distance than as a surface: hands, a cat, a carved grip.
A distance function takes (n,3) points and returns how far outside each one is."""
import math
import numpy as np
from kit import *


def smin(a, b, k):
    h = np.maximum(k - np.abs(a - b), 0) / k; return np.minimum(a, b) - h * h * k / 4
def smax(a, b, k): return -smin(-a, -b, k)
def cone(p, a, b, ra, rb):                                    # a rod with round ends, ra at a and rb at b
    a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; h = np.clip(((p - a) @ d) / (d @ d), 0, 1); return np.linalg.norm(p - a - h[:, None] * d, axis=1) - (ra + (rb - ra) * h)
def egg(p, c, r):                                             # an ellipsoid, near enough
    q = (p - np.asarray(c, float)) / r; k = np.linalg.norm(q, axis=1); g = np.linalg.norm(q / r, axis=1); return k * (k - 1) / np.maximum(g, 1e-9)
def slab(p, c, half, r=0.0):                                  # a box with rounded edges
    q = np.abs(p - np.asarray(c, float)) - np.asarray(half) + r; return np.linalg.norm(np.maximum(q, 0), axis=1) + np.minimum(q.max(1), 0) - r
def slope(f, p, e=3e-4):
    g = np.stack([f(p + np.eye(3)[i] * e) - f(p - np.eye(3)[i] * e) for i in range(3)], 1) / (2 * e); return g
def onto(f, p, n=6):                                          # slide points onto the surface
    p = np.asarray(p, float)
    for _ in range(n): g = slope(f, p); p = p - g * (f(p) / np.maximum((g * g).sum(1), .05))[:, None]
    return p


def nets(f, lo, hi, h):
    """Surface nets: quads (n,4) over points (m,3)."""
    lo, hi = np.asarray(lo, float), np.asarray(hi, float); n = np.ceil((hi - lo) / h).astype(int) + 1
    G = np.stack(np.meshgrid(*[lo[i] + h * np.arange(n[i]) for i in range(3)], indexing='ij'), -1).reshape(-1, 3)
    V = np.concatenate([f(q) for q in np.array_split(G, max(1, len(G) // 200000))]).reshape(n); I = V < 0
    c = n - 1; S = np.zeros(c); W = np.zeros((*c, 3))
    for ax in range(3):                                       # where the surface crosses each grid edge, summed into the four cells round it
        o = [i for i in range(3) if i != ax]
        for da in (0, 1):
            for db in (0, 1):
                s0 = [slice(None, -1)] * 3; s1 = [slice(None, -1)] * 3
                for i, d in ((o[0], da), (o[1], db)): s0[i] = s1[i] = slice(d, d - 1 or None)
                s1[ax] = slice(1, None); a, b = V[tuple(s0)], V[tuple(s1)]; x = (a < 0) != (b < 0); t = np.where(x, a / np.where(x, a - b, 1), 0)
                S += x; W[..., ax] += t * x; W[..., o[0]] += da * x; W[..., o[1]] += db * x
    on = S > 0; idx = np.full(c, -1); idx[on] = np.arange(on.sum()); P = lo + (np.argwhere(on) + W[on] / S[on][:, None]) * h; Q = []
    for ax in range(3):
        u, v = (ax + 1) % 3, (ax + 2) % 3; s0 = [slice(1, -1)] * 3; s1 = [slice(1, -1)] * 3; s0[ax] = slice(None, -1); s1[ax] = slice(1, None); a, b = I[tuple(s0)], I[tuple(s1)]
        for x, back in ((a & ~b, 0), (b & ~a, 1)):
            e = np.argwhere(x) + 1; e[:, ax] -= 1
            if not len(e): continue
            k = [e.copy() for _ in range(4)]; k[1][:, u] -= 1; k[2][:, u] -= 1; k[2][:, v] -= 1; k[3][:, v] -= 1; q = np.stack([idx[tuple(j.T)] for j in k], 1); Q.append(q[:, ::-1] if back else q)
    return P, np.concatenate(Q)


def sculpt(m, f, lo, hi, h, color, kind=PLAIN, fine=None, tuck=3):
    """Mesh the surface of f. color: '#hex' or fn(points, normals) -> (n,3). fine: a distance function with small creases, used for the normals."""
    P, Q = nets(f, lo, hi, h); P = onto(f, P, tuck); g = slope(fine or f, P); N = g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-9)
    if fine: P = onto(fine, P, 1)
    C = np.broadcast_to(rgb(color), P.shape) if isinstance(color, str) else color(P, N); T = np.concatenate([Q[:, [0, 1, 2]], Q[:, [0, 2, 3]]]); m.tris(P[T], N[T], C[T], kind, solid=False); return P, N


def ears(P):                                                  # triangles of a simple polygon, (n,2)
    P = np.asarray(P, float); idx = list(range(len(P))); out = []; cr = lambda a, b, c: (b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])
    if sum(cr((0, 0), P[i - 1], P[i]) for i in idx) < 0: idx.reverse()
    while len(idx) > 3:
        best = None
        for k in range(len(idx)):
            a, b, c = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]; A = cr(P[a], P[b], P[c])
            if A <= 1e-14: continue
            if any(min(cr(P[a], P[b], P[q]), cr(P[b], P[c], P[q]), cr(P[c], P[a], P[q])) > -1e-13 for q in idx if q not in (a, b, c)): continue
            e = A / max(np.sum((P[c] - P[a]) ** 2), 1e-12)
            if best is None or e > best[0]: best = (e, k, (a, b, c))
        if best is None: k = max(range(len(idx)), key=lambda k: cr(P[idx[k - 1]], P[idx[k]], P[idx[(k + 1) % len(idx)]])); best = (0, k, (idx[k - 1], idx[k], idx[(k + 1) % len(idx)]))
        out.append(best[2]); idx.pop(best[1])
    out.append(tuple(idx)); return np.array(out)

def rounded(pts, step=6):
    """A closed outline through points; (x, y) is a smooth point, (x, y, 1) a corner."""
    n = len(pts); out = []
    for i in range(n):
        a, b, c, d = (pts[(i + k) % n] for k in (-1, 0, 1, 2)); B, C = np.array(b[:2], float), np.array(c[:2], float); L = np.linalg.norm(C - B)
        tb = np.zeros(2) if len(b) > 2 else (C - np.array(a[:2])); tc = np.zeros(2) if len(c) > 2 else (np.array(d[:2]) - B)
        if len(b) > 2 and len(c) > 2: out.append(B); continue
        tb, tc = (t / max(np.linalg.norm(t), 1e-9) * L * .95 for t in (tb, tc))
        for t in np.arange(step) / step: out.append((2 * t ** 3 - 3 * t * t + 1) * B + (t ** 3 - 2 * t * t + t) * tb + (3 * t * t - 2 * t ** 3) * C + (t ** 3 - t * t) * tc)
    return np.array(out)

def cut(m, outline, t, bevel, color, kind=METAL, smooth=38, x=0.0, plane='zy'):
    """A plate of thickness t cut to an outline, its edges eased. The outline is (z, y); the plate faces +-x."""
    O = np.asarray(outline, float); O = O[np.linalg.norm(O - np.roll(O, 1, 0), axis=1) > 1e-7]
    if (O[:, 0] * np.roll(O[:, 1], -1) - np.roll(O[:, 0], -1) * O[:, 1]).sum() < 0: O = O[::-1]
    n = len(O); d = np.roll(O, -1, 0) - O; e = np.stack([d[:, 1], -d[:, 0]], 1); e /= np.linalg.norm(e, axis=1, keepdims=True); p = np.roll(e, 1, 0)       # e[i]: normal of edge i to i+1
    s = e + p; s /= np.maximum(np.linalg.norm(s, axis=1, keepdims=True), 1e-6); mit = np.minimum(1 / np.maximum((s * e).sum(1), .3), 2.0); In = O - s * (bevel * mit)[:, None]; soft = (e * p).sum(1) > math.cos(math.radians(smooth))
    X = lambda q, w: np.stack([np.full(len(q), x + w), q[:, 1], q[:, 0]], 1); D = lambda q, w=0: np.stack([np.full(len(q), w), q[:, 1], q[:, 0]], 1) / math.sqrt(1 + w * w)
    a, b = np.arange(n), (np.arange(n) + 1) % n; na = np.where(soft[a][:, None], s[a], e); nb = np.where(soft[b][:, None], s[b], e); T, N = [], []
    def quad(q0, q1, q2, q3, n0, n1, n2, n3): T.append(np.stack([q0, q1, q2], 1)); T.append(np.stack([q0, q2, q3], 1)); N.append(np.stack([n0, n1, n2], 1)); N.append(np.stack([n0, n2, n3], 1))
    H = t / 2 - bevel; quad(X(O[a], -H), X(O[b], -H), X(O[b], H), X(O[a], H), D(na), D(nb), D(nb), D(na)); tri = ears(O)
    for g in (-1, 1): f = np.broadcast_to([g * 1.0, 0, 0], (n, 3)); quad(X(O[a], g * H), X(O[b], g * H), X(In[b], g * t / 2), X(In[a], g * t / 2), D(na), D(nb), f, f); P = X(In, g * t / 2)[tri]; T.append(P); N.append(np.broadcast_to([g * 1.0, 0, 0], P.shape))
    m.tris(np.concatenate(T), np.concatenate(N), color, kind, solid=False)

def ribbon(m, pts, w, t, color, kind=METAL, up=(1, 0, 0)):    # a flat strip along a path, w across `up`
    pts = np.asarray(pts, float); T = np.gradient(pts, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); U = np.broadcast_to(np.asarray(up, float), pts.shape); U = U - T * (U * T).sum(1, keepdims=True); U = U / np.linalg.norm(U, axis=1, keepdims=True); V = np.cross(T, U)
    w = np.broadcast_to(np.asarray(w, float), len(pts)); t = np.broadcast_to(np.asarray(t, float), len(pts)); b = .22
    K = [(-1, -1 + b * 2), (-1, 1 - b * 2), (-1 + b, 1), (1 - b, 1), (1, 1 - b * 2), (1, -1 + b * 2), (1 - b, -1), (-1 + b, -1)]; R = np.stack([pts + U * (x * w / 2)[:, None] + V * (y * t / 2)[:, None] for x, y in K], 1); C = pts[:, None]
    nn = np.stack([U * x + V * y for x, y in ((-1, -.25), (-1, .25), (-.25, 1), (.25, 1), (1, .25), (1, -.25), (.25, -1), (-.25, -1))], 1); nn /= np.linalg.norm(nn, axis=2, keepdims=True); P, N = [], []
    for i in range(len(pts) - 1):
        for k in range(8): j = (k + 1) % 8; P += [[R[i, k], R[i, j], R[i + 1, j]], [R[i, k], R[i + 1, j], R[i + 1, k]]]; N += [[nn[i, k], nn[i, j], nn[i + 1, j]], [nn[i, k], nn[i + 1, j], nn[i + 1, k]]]
    for i, s in ((0, -1), (-1, 1)):
        for k in range(1, 7): P.append([R[i, 0], R[i, k], R[i, k + 1]]); N.append([T[i] * s] * 3)
    m.tris(P, N, color, kind, solid=False)

def stitches(m, path, color='#e9dcb8', every=.0036, r=.00042, fill=.62, lift=None):     # a line of thread, in dashes
    path = np.asarray(path, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]; at = lambda s: np.stack([np.interp(s, L, path[:, i]) for i in range(3)], -1)
    for s in np.arange(every * .3, L[-1] - every * fill, every):
        q = at(np.array([s, s + every * fill / 2, s + every * fill])); 
        if lift is not None: n = lift(q); q = q + n * np.array([-.3, .7, -.3])[:, None] * r
        m.tube(q, [r * .6, r, r * .6], color, CLOTH, 4, solid=False)
