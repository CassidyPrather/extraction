"""What is inside the church, and the gate at the head of the great stair."""
import copy, math
import numpy as np
from kit import *
import props as pr
from kit import rot
from props import tint, WOODC, WOODL, WOODD, IRONB, C, Sn, TAU
STN, STN2, CHALK, CREAM, MUST, TERRA2 = '#b5a88e', '#978b76', '#e8dfca', '#e4d2a4', '#d39a35', '#b9553a'
GOLD, INK = '#d2a044', '#27404e'
PANES = ['#d9912f', '#3f7f9c', '#a8433a', '#5f8f56', '#dccf9a', '#c9785a']


def flags(m, L, D, rng, y=.04):
    """Worn flagstones, laid square, with a paler run up the middle."""
    m.quad((-L / 2, y - .05, D / 2), (L / 2, y - .05, D / 2), (L / 2, y - .05, -D / 2), (-L / 2, y - .05, -D / 2), '#2c2620', PLAIN, (0, 1, 0))
    nz = 13; w = D / nz; nx = round(L / w); l = L / nx
    for i in range(nx):
        for j in range(nz):
            mid = abs(j - nz // 2) <= 1; c = (['#e2d3b0', '#a58a70'][(i + j) % 2] if mid else '#c2b190'); d = rng.normal(0, .0035)
            with m.at((-L / 2 + (i + .5) * l, y - .05, -D / 2 + (j + .5) * w)):
                X, Z = np.array([-l / 2, -l / 2 + .016, l / 2 - .016, l / 2]), np.array([-w / 2, -w / 2 + .016, w / 2 - .016, w / 2]); col = tint(c, rng, .86, 1.12); P = []; K = []
                for u in range(3):
                    for v in range(3):
                        q = [(u, v + 1), (u + 1, v + 1), (u + 1, v), (u, v)]; p = [(X[s], .05 + d if s in (1, 2) and t in (1, 2) else .040, Z[t]) for s, t in q]; k = [col if s in (1, 2) and t in (1, 2) else col * .30 for s, t in q]
                        P += [[p[0], p[1], p[2]], [p[0], p[2], p[3]]]; K += [[k[0], k[1], k[2]], [k[0], k[2], k[3]]]
                m.tris(P, [[(0, 1, 0)] * 3] * 18, col, STONE, solid=False); m.C[-1] = np.array(K)
    m.quad((-L / 2, y, D / 2), (L / 2, y, D / 2), (L / 2, y, -D / 2), (-L / 2, y, -D / 2), STN, STONE, (0, 1, 0)); pr.drop(m)


def cut(poly, o, d):
    """A convex pane cut along the line through o in direction d: what lies to its left, and to its right."""
    out = []
    for s in (1, -1):
        q = []
        for a, b in zip(poly, poly[1:] + poly[:1]):
            u, v = (s * (d[0] * (p[1] - o[1]) - d[1] * (p[0] - o[0])) for p in (a, b))
            if u >= 0: q.append(a)
            if u * v < 0: k = u / (u - v); q.append((a[0] + (b[0] - a[0]) * k, a[1] + (b[1] - a[1]) * k))
        out.append(q if len(q) > 2 else None)
    return out


def glazing(m, c, y0, w, spring, r, rng, keep=.80, what=0):
    """A round-headed window of leaded glass, z = 0 in the middle of the wall: one big plain picture in each, with the lake's work in it.
    what: 0 the sun over the water, 1 a boat, 2 a fish, 3 a heron and the moon."""
    e = r - .012; pr.rod(m, [(c + e, y0, 0), *[(c + e * math.cos(t), spring + e * math.sin(t), 0) for t in np.linspace(0, math.pi, 17)], (c - e, y0, 0)], .028, STN, STONE)          # the rebate it's all set in
    for k in (.27, .55, .82): m.box((w, .03, .03), IRONB, METAL, .003, pos=(c, y0 + (spring - y0) * k * 1.16, -.012), solid=False)          # iron across, to hold it against the wind
    e = r - .03; frame = [(-e, 0), (e, 0)] + [(e * math.cos(t), spring - y0 + e * math.sin(t)) for t in np.linspace(0, math.pi, 13)]; top = spring - y0 + r
    lead = lambda P, R=.009, shut=True: m.tube([(c + x, y0 + y, 0) for x, y in (list(P) + [P[0]] if shut else P)], R, '#3b3a38', METAL, 5, solid=False)
    def pane(P, col, z=0.):
        col = np.asarray(rgb(col)) * rng.uniform(.86, 1.10)
        for s in (1, -1):
            q = [(c + x, y0 + y, (.0015 + z) * s) for x, y in (P if s > 0 else P[::-1])]; m.tris([[q[0], q[a], q[a + 1]] for a in range(1, len(q) - 1)], [[(0, 0, s)] * 3] * (len(q) - 2), col, WEED, solid=False)
    def split(cells, o, d, where=lambda q: True):
        out = []
        for q in cells: out += [a for a in cut(q, o, d) if a] if where(np.mean(q, 0)) else [q]
        return out
    sea = [.95, 1.0, .80, .62][what]; sun = [(0, 1.95), (.26, 2.85), (-.22, 2.72), (.20, 2.70)][what]; cells = split([frame], (0, sea), (1, .05))
    for k, a in enumerate((8, 52, 97, 139)): cells = split(cells, sun, (math.cos(math.radians(a)), math.sin(math.radians(a))), lambda q: q[1] > sea)          # light goes out from it in rays
    for k in range(1, 3): cells = split(cells, (0, sea * k / 3), (1, (-.10, .08)[k % 2]), lambda q: q[1] < sea)
    cells = split(cells, (.12, 0), (.25, 1), lambda q: q[1] < sea / 3 or q[1] > sea * 2 / 3 and q[1] < sea); cells = split(cells, (-.2, 0), (-.2, 1), lambda q: sea / 3 < q[1] < sea * 2 / 3)
    night = what == 3; sky, water = (['#3d5f8c', '#5a7fa6', '#4a5590', '#6d8fb0'], ['#27566e', '#2f7378', '#3a6a92']) if night else (['#e8cf86', '#efe0b2', '#e2b45c', '#f0d9a0'] if what == 0 else ['#a9cbd0', '#d9e2c8', '#8fb9c8', '#e6dcae'], ['#2f7d92', '#3f9a94', '#2d5f8a'])
    for n, q in enumerate(cells):
        lead(q); x, y = np.mean(q, 0)
        if rng.random() > keep:                                      # knocked out, or a shard of it left in the lead
            if rng.random() < .35: continue
            a = rng.uniform(0, TAU); q = cut(q, (x + rng.normal(0, .06), y + rng.normal(0, .06)), (math.cos(a), math.sin(a)))[0]
            if q is None: continue
        pane(q, (water if y < sea else sky)[n % (3 if y < sea else 4)])
    disc = lambda x, y, a, b, n=20, t0=0.: [(x + a * math.cos(t), y + b * math.sin(t)) for t in np.linspace(0, TAU, n + 1)[:-1] + t0]
    def shape(P, col, z=.003): pane(P, col, z); lead(P, .011)
    shape(disc(*sun, *[(.27, .27), (.13, .13), (.13, .13), (.19, .19)][what]), '#e9e4cf' if night else '#e8852e')
    if what == 1:
        shape([(-.44, .98), (-.30, .74), (.28, .74), (.46, 1.02)], '#a8362c', .005); lead([(0, .98), (0, 2.35)], .014, False)
        shape([(.04, 1.10), (.45, 1.14), (.04, 2.24)], '#f2ead0'); shape([(-.04, 1.10), (-.04, 2.02), (-.38, 1.12)], '#d99a3a')
    if what == 2:
        a = math.radians(38); turn = lambda P: [(x * math.cos(a) - y * math.sin(a), 1.45 + x * math.sin(a) + y * math.cos(a)) for x, y in P]
        shape(turn([(-.36, 0), (-.58, .20), (-.52, 0), (-.58, -.20)][:2] + [(-.50, 0)]), '#d9832f'); shape(turn([(-.36, 0), (-.50, 0), (-.58, -.20)]), '#c96a2a')
        shape(turn(disc(0, 0, .42, .185, 22)), '#d8553a', .004); shape(turn([(-.02, .175), (.16, .15), (-.14, .33)][::1]), '#d9832f'); lead(turn([(.20, .15), (.14, 0), (.20, -.15)]), .010, False); shape(turn(disc(.29, .045, .035, .035, 10)), '#f2ead0', .007)
    if what == 3:
        for x in (-.10, .02): lead([(x, .18), (x + .02, .95)], .012, False)
        shape([(-.40, 1.02), (-.10, .86), (.14, .98), (.18, 1.20), (.02, 1.32), (-.16, 1.26)], '#e4e2d4', .004); shape([(.06, 1.24), (.18, 1.14), (.27, 1.48), (.12, 1.84), (.04, 1.80), (.14, 1.50)][:3] + [(.17, 1.52)], '#d3d6cc', .005)
        shape([(.17, 1.50), (.27, 1.48), (.16, 1.92), (.05, 1.92)], '#e4e2d4', .005); shape(disc(.13, 1.97, .10, .075, 12), '#e4e2d4', .006); shape([(.20, 2.01), (.20, 1.93), (.52, 1.90)], '#d9832f', .005)
        for x, h in ((-.46, .95), (-.38, .72), (.40, .86)): lead([(x, .05), (x + .05, h)], .008, False); shape(disc(x + .06, h + .06, .025, .09, 8), '#8a5a34', .004)


def rose(m, r, rng):
    """A round window of leaded glass, z = 0 in the middle of the wall: the sun, its rays, and water all round."""
    at = lambda q, a: (q * math.cos(a), q * math.sin(a)); m.tube(pr.loop(r - .012, 33, 'xy'), .028, STN, STONE, 8, solid=False)
    for a, b in (((-r, 0, -.014), (r, 0, -.014)), ((0, -r, -.014), (0, r, -.014))): m.tube([a, b], .012, IRONB, METAL, 6, solid=False)
    rings = ((0, .16, 1, ['#e8852e']), (.16, .37, 12, ['#efe0b2', '#e2b45c', '#f0d9a0', '#e8cf86']), (.37, r - .03, 12, ['#2f7d92', '#3f9a94', '#2d5f8a']))
    for q0, q1, n, cols in rings:
        m.tube(pr.loop(q1, 33, 'xy'), .010, '#3b3a38', METAL, 5, solid=False)
        for i in range(n):
            a0, a1 = (i + (q0 > .2) * .5) * TAU / n, (i + 1 + (q0 > .2) * .5) * TAU / n; t = np.linspace(a0, a1, 25 if n == 1 else 4)
            if n > 1: m.tube([(*at(q0, a0), 0), (*at(q1, a0), 0)], .008, '#3b3a38', METAL, 5, solid=False)
            if n > 1 and rng.random() < .14: continue
            P = [at(q1, a) for a in t] + [at(q0, a) for a in t[::-1]] * (n > 1); c = np.asarray(rgb(cols[i % len(cols)])) * rng.uniform(.86, 1.10)
            for s in (1, -1): q = [(x, y, .0015 * s) for x, y in (P if s > 0 else P[::-1])]; m.tris([[q[0], q[k], q[k + 1]] for k in range(1, len(q) - 1)], [[(0, 0, s)] * 3] * (len(q) - 2), c, WEED, solid=False)


def truss(m, D, H, rise, rng):
    """King post, struts and a tie on stone corbels."""
    b = lambda p, q, w, h: pr.beam(m, p, q, w, h, WOODD, rng, .012)
    b((0, H + .10, .42 - D / 2), (0, H + .10, D / 2 - .42), .20, .26); b((0, H + .2, 0), (0, H + rise - .12, 0), .18, .18)
    for s in (-1, 1):
        b((0, H - .12, s * D / 2), (0, H + rise - .18, 0), .18, .22); b((0, H + .45, s * .06), (0, H + rise * .54, s * D * .23), .12, .14)
        b((0, H - 1.15, s * (D / 2 - .56)), (0, H + .02, s * (D / 2 - 1.55)), .15, .15)                              # a brace down to the corbel
        with m.at((0, H - 1.3, s * (D / 2 - .5))):
            for k, (d, h) in enumerate(((.40, .13), (.29, .12), (.17, .12))): m.box((.34 - k * .05, h, d), STN, STONE, .02, pos=(0, .06 - k * .125, -s * d / 2), solid=False)
        with m.at((-.11, H + .14, s * .0)): m.box((.012, .34, .05), IRONB, METAL, .003, pos=(-.002, .1, s * .07), solid=False)


def vessel(m, rng, hull):
    """A model boat hung up in thanks, as they do in churches by the water. Hangs from the origin."""
    ring = rot(78, 0, 3) @ np.array([0, 1.08, 0]) - (0, 2.62, 0); m.tube([(0, 0, 0), tuple(ring)], .006, IRONB, METAL, 5, solid=False); m.ball(.013, IRONB, METAL, tuple(ring), seg=8, rings=5, solid=False)
    with m.at((0, -2.62, 0), yaw=78, roll=3):
        for z, x, y in ((-.40, .163, .262), (.40, .128, .288)):            # slung by both sides, from eyes in the rail
            for s in (-1, 1): m.tube([(0, 1.08, 0), (s * x, y + .022, z)], .0028, '#8a7a5c', CLOTH, 5, solid=False); m.tube([(s * x, y + .012 + .009 * C(a), z + .009 * Sn(a)) for a in np.linspace(0, TAU, 11)], .0020, IRONB, METAL, 5, solid=False); m.ball(.0055, '#8a7a5c', CLOTH, (s * x, y + .024, z), seg=6, rings=4, solid=False)
        hull(m, 1.15, .40, .24, '#a8433a', rng)
        m.box((.012, .10, .74), '#3a3029', WOOD, .003, pos=(0, .00, 0), solid=False)
        m.lathe([(.016, .05), (.010, .98), (0, 1.0)], WOODL, WOOD, 8, solid=False); m.tube([(0, .30, .56), (0, .42, .86)], .008, WOODL, WOOD, 6, solid=False)
        for y, w in ((.40, .50), (.84, .36)): m.tube([(-w / 2, y, .02), (w / 2, y, .02)], .007, WOODL, WOOD, 6, solid=False)
        m.grid(lambda u, v: np.stack([(u - .5) * (.48 - .13 * v), .41 + .42 * v, .03 + .075 * np.sin(v * math.pi) * (1 - .5 * (2 * u - 1) ** 2)], -1), 8, 7, '#e3d8bd', CLOTH, True, solid=False)
        stay = lambda t: np.array([0, .973 - .565 * t, .004 + .852 * t]); m.tube([stay(0), stay(1)], .0025, '#5c4a34', CLOTH, 4, solid=False)
        def jib(u, v): return np.stack([.050 * np.sin(u * math.pi) ** .8 * np.sin(v * math.pi) + 0 * u, .325 + .085 * u + (h_(u) - .325 - .085 * u) * v, .045 + .775 * u + .012 * np.sin(v * math.pi)], -1)          # its luff runs on the stay, its belly is to leeward
        h_ = lambda u: .973 - .565 * (.055 + .905 * u); m.grid(jib, 10, 8, '#e3d8bd', CLOTH, True, solid=False)
        for s in (-1, 1):
            for z in (-.06, -.15, -.24): m.tube([(s * (.197 - .06 * max(0, -z - .15)), .245, z), (0, .92, -.006)], .0022, '#5c4a34', CLOTH, 4, solid=False); m.box((.010, .016, .012), WOODD, WOOD, .002, pos=(s * (.199 - .06 * max(0, -z - .15)), .250, z), solid=False)          # shrouds stand behind the mast, and leave the sail alone
        m.grid(lambda u, v: np.stack([.014 * np.sin(u * 7) * u, .945 + (v - .5) * .055 * (1 - .92 * u), .012 + .17 * u], -1), 8, 2, '#3f6f8f', CLOTH, True, solid=False)          # one wind for sail and pennant


def skin(m, V, color, kind=STONE, crease=40, wrap=True, ends=(0, 0), across=True):
    """A skin over rings of points V, (rings, points, 3): each edge stays sharp if it turns more than `crease`. ends: which of the two to close. across: the grain runs round it, not from ring to ring."""
    V = np.asarray(V, float); n, k = V.shape[:2]; W = np.concatenate([V, V[:, :1]], 1) if wrap else V; q = W.shape[1] - 1; A, B, C_, D_ = W[:-1, :-1], W[:-1, 1:], W[1:, 1:], W[1:, :-1]
    F = np.cross(C_ - A, D_ - B); mid = np.repeat(((V[:-1] + V[1:]) / 2).mean(1)[:, None], q, 1); F *= np.sign((F * ((A + B + C_ + D_) / 4 - mid)).sum() or 1); F = norm(F); cos = math.cos(math.radians(crease))
    def at_(di, dj):
        S = np.zeros_like(F)
        for a in (di - 1, di):
            for b in (dj - 1, dj):
                i, j = np.arange(n - 1) + a, np.arange(q) + b; ok = ((i >= 0) & (i < n - 1))[:, None] & ((j >= 0) & (j < q) | wrap)[None]; G = F[np.clip(i, 0, n - 2)][:, j % q]; S += G * (ok & ((G * F).sum(-1) > cos))[..., None]
        return norm(S + F * 1e-6)
    N = [at_(0, 0), at_(0, 1), at_(1, 1), at_(1, 0)]; flat = lambda Q: np.concatenate([np.stack([Q[0], Q[1], Q[2]], 2), np.stack([Q[0], Q[2], Q[3]], 2)]).reshape(-1, 3, *Q[0].shape[2:]); P = [A, B, C_, D_]
    lay = lambda ax, Q: np.concatenate([np.zeros((1,) + Q.shape[1:]) if ax == 0 else np.zeros(Q.shape[:1] + (1,)), np.cumsum(Q, ax)], ax); along, round_ = lay(0, np.linalg.norm(np.diff(W, axis=0), axis=2).mean(1)[:, None] * np.ones(q + 1)), lay(1, np.linalg.norm(np.diff(W, axis=1), axis=2).max(0)[None] * np.ones((n, 1)))
    g = [flat([X[:-1, :-1], X[:-1, 1:], X[1:, 1:], X[1:, :-1]]) for X in ((round_, along - along.mean()) if across else (along, round_ - round_.mean()))]; T, M = flat(P), flat(N); ok = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) > 1e-10
    m.tris(T[ok], M[ok], color(T[ok]) if callable(color) else color, kind, solid=False, grain=[x[ok] for x in g] if kind in GRAINED else None)
    for e, R, d in zip(ends, (V[0], V[-1]), (V[0] - V[1], V[-1] - V[-2])):
        if e: c = R.mean(0); nn = norm(np.cross(R - c, np.roll(R, -1, 0) - c).sum(0)); nn = nn * np.sign(nn @ d.mean(0) or 1); T = np.stack([np.tile(c, (k, 1)), R, np.roll(R, -1, 0)], 1); m.tris(T, np.broadcast_to(nn, T.shape), color(T) if callable(color) else color, kind, solid=False)


def hoop(m, K, prof, color, kind=STONE, crease=40, ends=(0, 0), across=True):
    """A moulding carried round corners K, [(x, z)..], and mitred at each. prof: [(how far out, y)..]."""
    K = np.asarray(K, float); r = lambda q, s: np.roll(q, s, 0); e = r(K, -1) - K; o = norm(np.column_stack([e[:, 1], -e[:, 0]])); o *= np.sign((o * ((K + r(K, -1)) / 2 - K.mean(0))).sum(1, keepdims=True)); v = o + r(o, 1); v /= (v * o).sum(1, keepdims=True)
    skin(m, [np.column_stack([K[:, 0] + d * v[:, 0], np.full(len(K), y), K[:, 1] + d * v[:, 1]]) for d, y in prof], color, kind, crease, ends=ends, across=across)


def sweep(m, E, a, b, color, kind=WOOD, n=1, crease=40, bend=None):
    """Outline E, [(to its right, up)..], carried from a to b and cut off upright at either end, as a stair wants it."""
    a, b, E = np.asarray(a, float), np.asarray(b, float), np.asarray(E, float); d = b - a; s = norm(np.cross((0, 1., 0), d)); V = np.array([a + d * t + E[:, :1] * s + E[:, 1:] * (0, 1., 0) for t in np.linspace(0, 1, n + 1)])
    skin(m, bend(V) if bend else V, color, kind, crease, ends=(1, 1), across=False)


def box4(x, z, cx=0., cz=0.): return [(cx - x, cz - z), (cx + x, cz - z), (cx + x, cz + z), (cx - x, cz + z)]
def bump(m, size, pos=(0, 0, 0)):
    """Something to walk into, and no more."""
    m.box(size, '#808080', pos=pos); [getattr(m, k).pop() for k in 'PNCKSG']


def knock(m, at, n, r, color, i=-1, rough=.012):
    """Break a corner off the last piece: what lies beyond the plane through `at`, facing n, is pushed back to it, unevenly."""
    R, t = m.stack[-1]; at, n = R @ np.asarray(at, float) + t, norm(R @ np.asarray(n, float)); A = np.concatenate([m.N[i], m.C[i], m.S[i][..., None], m.G[i][..., None]], 2); k = m.K[i][0]
    P, A = subdivide(m.P[i], A, lambda q: np.maximum(.045, (np.linalg.norm(q - at, axis=-1) - r) * 1.4)); f = lambda P: (P - at) @ n + rough * (noise(P * 23) - .5) + (np.linalg.norm(P - at, axis=-1) > .11) * -9.; X = np.concatenate([P, A], 2); d = f(P); cut = (d.min(1) < -1e-5) & (d.max(1) > 1e-5); out = [X[~cut]]
    for T, e in zip(X[cut], d[cut]):                         # first a clean line round the break
        for s in (1, -1):
            Q = []
            for a in range(3):
                b = (a + 1) % 3
                if e[a] * s >= 0: Q.append(T[a])
                if e[a] * e[b] < 0: Q.append(T[a] + (T[b] - T[a]) * e[a] / (e[a] - e[b]))
            for q in range(1, len(Q) - 1): out.append(np.stack([Q[0], Q[q], Q[q + 1]])[None])
    X = np.concatenate(out); P, A = X[..., :3], X[..., 3:]; d = f(P); w = d.mean(1) > 2e-5; Q = P - n * (np.maximum(d, 0) + rough * np.clip(d / .012, 0, 1) * (noise(P * 60) * 1.1 - .1))[..., None]; F = norm(np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0])); F *= np.sign(F @ n + 1e-9)[:, None]
    A[w, :, :3] = norm(F[w] * .6 + n * .4)[:, None]; A[w, :, 3:6] = rgb(color) * (.80 + .4 * noise(Q[w] * 45))[..., None]; ok = np.linalg.norm(np.cross(Q[:, 1] - Q[:, 0], Q[:, 2] - Q[:, 0]), axis=1) > 1e-8
    m.P[i], m.N[i], m.C[i], m.S[i], m.G[i], m.K[i] = Q[ok], A[ok][..., :3], A[ok][..., 3:6], A[ok][..., 6], A[ok][..., 7], np.full(ok.sum(), k)


def sunk(m, R, color, kind=STONE):
    """A face worked in steps, looking along +z. R: rectangles one inside another, (x0, y0, x1, y1, z); the last is left open."""
    skin(m, [[(a, b, z), (c, b, z), (c, d, z), (a, d, z)] for a, b, c, d, z in R], color, kind, 30); m.N[-1] = m.N[-1] * np.sign((m.N[-1] @ m.stack[-1][0])[..., 2].sum())


def anchor(m, c):
    """Cut in relief on a panel, a rope thrown round it. The panel's face is z = 0, what's here stands half out of it."""
    kw = dict(color=c, kind=STONE, solid=False); crv = pr.curve
    m.tube([(0, .170, .002), (0, .10, .001), (0, -.06, .001), (0, -.168, .003)], [.0125, .0135, .016, .019], seg=10, flat=1, **kw)
    m.tube(pr.loop(.030, 17, 'xy', (0, .200, .003)), .0085, seg=7, **kw); m.tube([(-.098, .128, .001), (-.05, .133, .003), (0, .135, .005), (.05, .133, .003), (.098, .128, .001)], [.0095, .0125, .0145, .0125, .0095], seg=10, **kw)
    for s in (-1, 1): m.ball(.0165, pos=(s * .104, .128, .001), seg=9, rings=5, **kw)
    m.tube(crv([(-.158, -.045, .002), (-.137, -.105, .002), (-.082, -.158, .003), (0, -.180, .004), (.082, -.158, .003), (.137, -.105, .002), (.158, -.045, .002)], 2), np.r_[.004, np.interp(np.linspace(0, 1, 12), [0, .2, .5, .8, 1], [.0085, .0115, .0195, .0115, .0085])], seg=9, **kw)
    for s in (-1, 1):                                        # the flukes, ridged like a leaf
        o, d, w = np.array([s * .150, -.070, .003]), norm(np.array([-s * .62, .30, 0])), norm(np.array([s * .30, .62, 0])); E = [o + w * a + d * b for a, b in ((-.052, .004), (-.030, .034), (.004, .046), (.040, .030), (.070, -.006))]; E = [*E, o + w * .004 - d * .010]; top = o + w * .006 + d * .014 + (0, 0, .014)
        T = np.array([[top, E[j], E[(j + 1) % 6]] for j in range(6)]); F = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); F *= np.sign(F[:, 2:]); m.tris(T, np.repeat(norm(F)[:, None], 3, 1), c, STONE, solid=False)
    t = np.linspace(0, 1, 26); x = .036 * np.sin(t * TAU * 1.25 + .5) * (1 + .5 * t); m.tube(np.stack([x, .176 - .325 * t, .004 + .0135 * np.exp(-(x / .020) ** 2)], 1), .0052, seg=6, **kw)


def cross(m, c):
    """A brass altar cross on three steps, facing +z, standing on y = 0."""
    ring = lambda r, y0, y1: [(r, y0), (r, y1 - .005), (r - .005, y1)]
    m.lathe([(0, 0), *ring(.108, 0, .020), *ring(.084, .020, .038), *ring(.060, .038, .054), (.034, .060), (.022, .078), (.020, .106), (.033, .113), (.0395, .121), (.0415, .131), (.0395, .141), (.033, .149), (.0205, .157), (.035, .173), (.036, .184), (0, .188)], c, METAL, 24, solid=False, crease=56)
    X = .735
    for a, L, wide in ((0, .235, 0), (90, .225, 0), (-90, .225, 0), (180, X - .180, 1)):
        r = np.r_[0, .04, .5 * L, .72 * L, L - .040, L - .022, L - .008, L] if not wide else np.array([0, .04, .2, .38, L - .05, L]); w = np.interp(r, [0, L * .7, L - .040, L - .022, L - .008, L], [.0205, .0165, .020, .0255, .031, .031]) if not wide else np.interp(r, [0, L - .05, L], [.0205, .0285, .031]); h, e = .0045 + .40 * np.minimum(w, .022), .0022
        with m.at((0, X, 0), roll=a):
            skin(m, [[(0, y, d), (b, y, e), (b, y, -e), (0, y, -d), (-b, y, -e), (-b, y, e)] for y, b, d in zip(r, w, h)], c, METAL, 25, ends=(0, 1))
            if not wide:
                for x, y, q in ((0, L + .010, .0150), (-.029, L - .010, .0125), (.029, L - .010, .0125)): m.ball(q, c, METAL, (x, y, 0), 1, 9, 5, solid=False)
    with m.at((0, X, 0), pitch=90): m.lathe([(0, -.017), (.036, -.017), (.042, -.012), (.042, .012), (.036, .0165), (.028, .0135), (.0235, .0145), (.015, .0250), (0, .0275)], c, METAL, 24, solid=False, crease=38)


def altar(m, rng):
    """A stone altar with its cloth and its cross, looking along +x. Its foot is at y = .2, on the step."""
    r = np.random.default_rng(31); X, Y = -.2, 1.31; stone = lambda c, lo=.95, hi=1.05: tint(c, r, lo, hi); aged = lambda c, k=.22: lambda V: c * (1 - k / 2 + k * fbm(V * 5.1 + 3, 3) - .16 * np.clip((.62 - V[..., 1]) / .3, 0, 1) * noise(V * 9))[..., None]
    bump(m, (.9, 1.0, 2.2), (X, .7, 0)); bump(m, (1.1, .12, 2.5), (X, 1.25, 0)); m.box((.80, 1.08, 2.1), CHALK, STONE, 0, pos=(X, .75, 0), solid=False); pr.drop(m)
    with m.at((X, 0, 0)):
        hoop(m, box4(.51, 1.16), [(0, .2), (0, .288), (-.007, .300), (-.030, .3195), (-.09, .3215)], stone(STN2), STONE, 25)
        hoop(m, box4(.45, 1.10), [(-.02, 1.106), (.006, 1.106), (.010, 1.110), (.010, 1.126), (.016, 1.128), *[(.016 + .034 * (1 - C(a)), 1.128 + .034 * Sn(a)) for a in np.radians([18, 36, 54, 72, 90])], (.056, 1.162), (.056, 1.176), (.066, 1.176), (.066, 1.192)], stone(STN), STONE, 34)
        hoop(m, box4(.55, 1.25), [(-.12, 1.19), (-.006, 1.19), (0, 1.196), (0, 1.297), (-.004, 1.306), (-.013, Y)], stone(STN), STONE, 48, (0, 1))
        top = m.P.pop(); q = [getattr(m, k).pop() for k in 'NCKSG']; m.P[-1] = np.concatenate([m.P[-1], top]); [getattr(m, k).__setitem__(-1, np.concatenate([getattr(m, k)[-1], x])) for k, x in zip('NCKSG', q)]          # its top and sides in one, so that a break runs over the edge
        knock(m, (.530, 1.274, 1.226), (.62, .55, .60), .045, '#c6b898'); knock(m, (.532, 1.226, -1.236), (.66, -.42, -.60), .038, '#c2b392')
        a, b, y0, y1, e = .45, 1.10, .3215, 1.106, .013; body = '#d9cfb8'
        for sx in (-1, 1):
            for sz in (-1, 1): m.quad((sx * a, y0, sz * (b - e)), (sx * (a - e), y0, sz * b), (sx * (a - e), y1, sz * b), (sx * a, y1, sz * (b - e)), stone(body, 1.06, 1.12), STONE, (sx, 0, sz), solid=False)
        for yaw, out, half, joints in ((90, a, b - e, (-.365, .365)), (0, b, a - e, ()), (180, b, a - e, ())):          # the front is three slabs, each cut with its own panel
            with m.at((out * Sn(math.radians(yaw)), 0, out * C(math.radians(yaw))), yaw=yaw):
                xs = [-half, *joints, half]
                for i, (u, v) in enumerate(zip(xs, xs[1:])):
                    c = stone(body, .93, 1.05); f0, f1 = (.125 if i == 0 else .062, .125 if i == len(xs) - 2 else .062) if joints else (.10, .10); g0, g1 = (.0 if i == 0 else .004, .0 if i == len(xs) - 2 else .004); lo, hi = y0 + .098, y1 - .075; q = (u + f0, lo, v - f1, hi); IN = lambda d, z: (q[0] + d, q[1] + d, q[2] - d, q[3] - d, z)
                    sunk(m, [(u, y0, v, y1, -.006), (u + g0, y0, v - g1, y1, 0), IN(0, 0), IN(.020, -.013), IN(.023, -.013), IN(.023, -.036)], aged(c)); w = IN(.023, -.036)
                    m.grid(lambda s, t: np.stack([w[0] + (w[2] - w[0]) * s, w[1] + (w[3] - w[1]) * t, w[4] + .0022 * (noise(np.stack([s * 9 + i * 7, t * 11, s * 0 + yaw], -1)) - .5) * np.sin(s * math.pi) * np.sin(t * math.pi) * 2], -1), 4, 5, lambda V: aged(c * .95, .30)(V), STONE, solid=False)
                    if i == 1 and joints:
                        with m.at(((w[0] + w[2]) / 2, w[1] + .238, w[4]), scale=.98): anchor(m, c * 1.05)
                    k = 9; s = np.linspace(w[0] - .0, w[2] + .0, k + 1); h = (.010 + .017 * noise(np.stack([s * 7, s * 0 + i * 3.3 + yaw, s * 0], -1))) * np.clip(np.minimum(s - w[0] + .02, w[2] - s + .02) * 14, .25, 1); D_ = .0345 + 0 * s          # what the lake left on the sill
                    T = [(1., 0), (.55, .22), (.18, .74), (0, 1)]; V = np.array([np.stack([s, w[1] + h * y - .0004, w[4] + D_ * z], 1) for z, y in T]); m.grid(lambda a_, b_: V[np.round(a_ * 3).astype(int), np.round(b_ * k).astype(int)], 3, k, lambda V_: rgb(pr.MUD) * (.72 + .5 * noise(V_ * 50))[..., None], PLAIN, sway=lambda a_, b_: 0 * a_ + 1., solid=False); m.N[-1] = m.N[-1] * np.sign((m.N[-1] @ m.stack[-1][0])[..., 1:2] + 1e-9)
        m.quad((-a, y0, -b + e), (-a, y0, b - e), (-a, y1, b - e), (-a, y1, -b + e), stone(body), STONE, (-1, 0, 0), solid=False)
        j = len(m.P); linen(m, r, Y); m.woven(j)
        with m.at((-.42, Y + .0028, 0), yaw=90): cross(m, '#a9803a')


def linen(m, r, Y, X0=.538, W=1.47, L=.372, rho=.0155):
    """An altar cloth: over the top, round the edge and down the front in six soft folds, hemmed, with a border of lace. In the altar's own frame."""
    amp = r.uniform(.72, 1.15, 6); t0 = r.uniform(0, 6, 2); c = rgb('#e9e0cc')
    def bow(u): p = 6 * (u + .013 * np.sin(TAU * u) * np.sin(TAU * 1.5 * u + t0[0])); k = np.clip(np.floor(p), 0, 5).astype(int); return (.5 - .5 * np.cos(TAU * p)) ** 1.25 * amp[k], np.sin(TAU * p) * amp[k]
    def on(u, s, out=0.):                                    # u: across; s: metres past the edge, or before it
        f, g = bow(u); q = np.clip(s / rho, 0, math.pi / 2); dn = np.maximum(s - rho * math.pi / 2, 0); w = np.clip(s / L, 0, 1.2); w = w * w * (3 - 2 * np.minimum(w, 1)) * .55 + w * .45; rim = np.clip(np.minimum(u, 1 - u) * W / .010, 0, 1); lift = .0030 * rim ** .5 + out
        R = rho - .0030 + lift; return np.stack([X0 + np.minimum(s, 0) + R * np.sin(q) + w * (.054 * f + .004) , Y + .0030 - rho + R * np.cos(q) - dn - .005 * w * (1 - f), (u - .5) * W * (1 + .012 * w) - .011 * w * g], -1)
    us = np.r_[0, .004, .0075, .0195, .0225, np.linspace(.0225, .9775, 40)[1:-1], .9775, .9805, .9925, .996, 1]; hem = L - .034; ss = np.r_[-1.055, -1.052, -.5, 0, np.linspace(0, rho * math.pi / 2, 5)[1:], .065, .12, .18, .24, .243, .255, .258, .298, hem, hem + .0015, hem + .0045, L - .003, L]; n, k = len(us) - 1, len(ss) - 1
    thick = lambda u, s: .0024 * ((s >= hem + .001) & (s < L - .0005) | (u > .0045) & (u < .02) | (u > .98) & (u < .9955))          # doubled where it's hemmed
    pick = lambda a, q: q[np.round(a * (len(q) - 1)).astype(int)]
    def dye(u, s):
        f, _ = bow(u); w = np.clip(s / L, 0, 1); V = np.stack([u * 9, s * 6, 0 * u], -1); q = c * (1 - .30 * w * (1 - f) ** 1.6 - .05 * noise(V * 2))[..., None]; q = q * (1 - np.clip(.42 * (w - .62) + .5 * (fbm(V + 5, 3) - .5), 0, .34)[..., None] * (rgb('#ffffff') - rgb('#c9ab78')))
        band = ((s > .2415) & (s < .2565))[..., None]; q = q * np.where((np.abs(s - hem - .0015) < 1e-4) | (np.abs(u - .0225) < 1e-4) | (np.abs(u - .9775) < 1e-4), .74, 1)[..., None]; return np.where(band, rgb('#5f8494') * (.72 + .28 * f[..., None]), q)
    def put(u0, s0, back):
        i = np.arange(k + 1)[s0:]; S_ = ss[i]
        f = lambda a, b: on(pick(a, us), pick(b, S_), thick(pick(a, us), pick(b, S_))); a, b = np.meshgrid(np.linspace(0, 1, n + 1), np.linspace(0, 1, len(S_)), indexing='ij'); K_ = dye(pick(a, us), pick(b, S_)); m.grid(f, n, len(S_) - 1, lambda V: K_, CLOTH, solid=False)
        m.N[-1] = m.N[-1] * np.sign((m.N[-1] @ (m.stack[-1][0] @ (.6, .8, 0))).mean())
        if back: m.P[-1] = m.P[-1][:, ::-1]; m.N[-1] = -m.N[-1][:, ::-1]; m.C[-1] = m.C[-1][:, ::-1] * .8
    put(0, 0, False); put(0, 10, True)
    # lace: a row of round scallops, each a hoop, three bars and a half-moon
    N_ = 19; w = .985 / N_ / 2; P, ln = [], lambda a, q: (a * w * .985, L - .004 + q)
    for j in range(N_):
        uc = .0075 + (j + .5) * .985 / N_; a = np.linspace(0, math.pi, 9); ro, ri = .038, .70; p = lambda th, rr: (uc + math.cos(th) * w * rr, L - .0035 + math.sin(th) * ro * rr)
        for x, y in zip(a, a[1:]): P += [[p(x, 1.), p(y, 1.), p(y, ri)], [p(x, 1.), p(y, ri), p(x, ri)]]
        q = np.linspace(0, math.pi, 7); P += [[p(q[0], .40), p(x, .40), p(y, .40)] for x, y in zip(q[1:], q[2:])]
        for x in np.radians([42, 90, 138]): P += [[p(x - .20, .38), p(x - .085, .72), p(x + .085, .72)], [p(x - .20, .38), p(x + .085, .72), p(x + .20, .38)]]
    P = np.array(P); T = on(P[..., 0], P[..., 1], .0004); du = on(P[..., 0] + 1e-3, P[..., 1]) - on(P[..., 0] - 1e-3, P[..., 1]); N = norm(np.cross(du, np.array([0., -1, 0]))); N = N * np.sign(N[..., :1]); K_ = dye(P[..., 0], P[..., 1] * 0 + L * .9) * 1.06
    for s in (1, -1): m.tris(T[:, ::s], N[:, ::s] * s, K_[:, ::s], CLOTH, solid=False)


def reredos(m, rng):
    """Painted boards behind the altar: a boat, and more stars than fish. Faces +z."""
    side, mid = (-1.36, 1.10, 2.15), (0, 1.46, 2.75); q = np.random.default_rng(23); boards, pics = [], []; own = lambda i: (1 + .13 * math.sin(i * 2.39996)) * (1 + np.array([.03, 0, -.04]) * math.sin(i * 1.7))
    where = (2.4, 36.1, 8.1, 11.4, 19.0), (9.9, 5.2, 14.35, 23.5, 31.0), (17.1, 26.3, 24.2, 29.6, 38.7)          # which stretch of the paint's wear each board gets, chosen so the boat can still be made out
    top = lambda x, w, h, u: h - .38 + np.sqrt(np.maximum((w / 2) ** 2 - (u - x) ** 2, 0)) * .76; sea = lambda u: 1.425 + .010 * np.sin(u * 7 + 1)
    def paint(P, z, c): pics.append((np.asarray(P, float).reshape(-1, 3, 2), z, c if callable(c) else (lambda V, c=rgb(c) if isinstance(c, str) else np.asarray(c): np.broadcast_to(c, (*V.shape[:2], 3)))))
    def between(A, B): A, B = np.asarray(A, float), np.asarray(B, float); return np.concatenate([np.stack([A[:-1], A[1:], B[1:]], 1), np.stack([A[:-1], B[1:], B[:-1]], 1)])
    def line(pts, w): p = np.asarray(pts, float); d = np.gradient(p, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True); o = np.stack([-d[:, 1], d[:, 0]], 1) * np.broadcast_to(w, len(p))[:, None] / 2; return between(p + o, p - o)
    for i, (x, w, h) in enumerate((side, mid, (-side[0], *side[1:]))):
        for u, v in zip((g := np.linspace(-w / 2 + .01, w / 2 - .01, 13)), g[1:]): m.quad((x + u, .92, .034), (x + v, .92, .034), (x + v, top(0, w, h, v) - .01, .034), (x + u, top(0, w, h, u) - .01, .034), '#1c1a18', WOOD, (0, 0, 1), solid=False)          # behind the gaps
        for k in range(5):                                   # each board takes sky and sea in one coat, so both flake with its grain
            bw = w / 5; bx = x - w / 2 + (k + .5) * bw; a, b = bx - bw / 2 + .003, bx + bw / 2 - .003; col = tint(['#356078', '#2b4d66', '#356078'][i], rng, .86, 1.1); g = np.linspace(a, b, 4); P, C_ = [], []
            for lo, hi, c0, c1 in ((0 * g + .9, sea(g), rgb('#1f4a55') * .85, rgb('#2f6a74')), (sea(g), sea(g) + .30, pr.mix(col, '#5f8d99', .45), col), (sea(g) + .30, top(x, w, h, g), col, col * .82)):
                P.append(between(np.stack([g, lo], 1), np.stack([g, hi], 1))); C_.append(np.concatenate([np.tile(np.stack([c0, c0, c1]), (3, 1, 1)), np.tile(np.stack([c0, c1, c1]), (3, 1, 1))]))
            P, n, wear = np.concatenate(P), len(m.P), where[i][k]; boards.append((a, b, bx, wear, 1 + .10 * math.sin(k * 2.4 + i))); m.tris(np.concatenate([P, np.full((*P.shape[:2], 1), .04)], -1), np.tile((0., 0., 1.), (len(P), 3, 1)), np.concatenate(C_) * boards[-1][4] / own(n), PAINT, solid=False, grain=(P[..., 1] + wear - n * .61803 % 1 * 40, P[..., 0] - bx))
        at = [(x + w / 2 * math.cos(t), h - .38 + w / 2 * .76 * math.sin(t)) for t in np.linspace(0, math.pi, 23)]; m.tube([(x + w / 2, .9, .055)] + [(*p, .055) for p in at] + [(x - w / 2, .9, .055)], .034, GOLD, WOOD, 11, solid=False)
        ins = [(x + (w / 2 - .036) * math.cos(t), h - .38 + (w / 2 * .76 - .036) * math.sin(t), .047) for t in np.linspace(0, math.pi, 17)]; m.tube([(ins[0][0], .92, .047)] + ins + [(ins[-1][0], .92, .047)], .011, '#8c3b2c', WOOD, 5, solid=False)
    # the shelf it all stands on, its brackets, and a turned shaft over each joint
    sweep(m, [(-.02, -.036), (.075, -.036), (.084, -.030), (.086, -.020), (.096, -.010), (.112, -.004), (.118, .004), (.118, .022), (.112, .031), (.10, .034), (-.02, .034)], (1.995, .90, 0), (-1.995, .90, 0), rgb(GOLD) * .94, WOOD, 1, 34)
    for s in (-1, 1):
        for x, h in ((.77, 2.75), (1.935, 2.15)):
            with m.at((s * x, 0, 0), yaw=-90): pr.sawn(m, [(-.02, .69), (.012, .69), *map(tuple, pr.curve([(.030, .700, 0), (.040, .735, 0), (.052, .785, 0), (.085, .820, 0), (.098, .842, 0)], 2)[:, :2]), (.100, .866), (-.02, .866)], .075, WOODC, WOOD, .007)
            with m.at((s * x, .90, .075)): t = h - 1.14; m.lathe([(.043, .02), (.043, .062), (.035, .069), (.039, .080), (.025, .098), (.031, t * .5), (.024, t - .19), (.033, t - .182), (.033, t - .172), (.026, t - .164), (.045, t - .130), (.045, t - .118), (.020, t - .106), *[(.041 * C(a), t - .062 + .041 * Sn(a)) for a in np.radians([-60, -25, 10, 48])], (0, t - .020)], WOODC, WOOD, 12, solid=False, crease=55)
    def star(x, y, r, c, turn=0., n=5, thin=.42):            # each point has a light side and a dark one
        a = np.arange(2 * n) * math.pi / n + math.pi / 2 + turn; R = np.where(np.arange(2 * n) % 2 == 0, r, r * thin); p = np.stack([x + R * np.cos(a), y + R * np.sin(a)], 1); c = rgb(c)
        for o in (0, 1): paint([[(x, y), p[k], p[(k + 1) % (2 * n)]] for k in range(o, 2 * n, 2)], .0416, c * (1.08, .70)[o])
    for _ in range(46):
        i = int(rng.integers(0, 3)); x, w, h = ((-1.36, 1.0, 1.85), (0, 1.3, 2.55), (1.36, 1.0, 1.85))[i]; x, y, r = x + rng.uniform(-.45, .45) * w, rng.uniform(1.72, h), rng.uniform(.014, .034)
        if i == 1 and abs(x) < .55 and y < 2.30: continue    # that's where the sails are
        star(x, y, r * 1.1, ['#d2a044', '#dcb25c', '#cfc08c'][q.integers(3)], q.normal(0, .25))
    star(0, 2.425, .115, GOLD, 0, 8, .38)
    for j, (x, w) in enumerate(((-1.36, 1.02), (0, 1.38), (1.36, 1.02))):          # water, in three combed bands that run out to nothing
        for k, c in enumerate(('#7fb0b4', '#5c94a0', '#8fb8b4')):
            u = np.linspace(-w / 2, w / 2, 37); v = u / w + .5; fade = np.clip(np.minimum(v, 1 - v) * 7, 0, 1) ** .7; p = u * 15 + k * 2 + x; y = 1.42 - k * .175 + (.024 * np.sin(p) + .006 * np.sin(2 * p + 1)) * (.5 + .5 * fade)
            for dy, wd, z, tone in ((0, .020, .0428, 1), (-.026, .009, .0428, .72)): s = slice(0, None) if dy == 0 else slice(2 + k % 2, -3); paint(line(np.stack([x + u, y + dy], 1)[s], np.maximum(wd * fade * (.75 + .35 * np.sin(p + .6)), .0006)[s]), z, rgb(c) * tone)
        for k in range(3):                                   # fish
            fx, fy, s = x + rng.uniform(-.32, .32), 1.327 - k * .175, rng.choice([-1, 1]); L = q.uniform(.078, .098); c = rgb(['#d8c890', '#cfa86a', '#c9cfc0'][q.integers(3)]); R = rot(roll=q.normal(0, 5))[:2, :2]
            on = lambda P: np.asarray(P) @ R.T * (s, 1) + (fx, fy); t = np.array([0, .06, .16, .32, .5, .7, .88, 1]); X = L * (1 - 2 * t); up = L * np.array([.02, .15, .25, .32, .29, .19, .09, .06]); dn = -up * np.array([1, .9, .92, .95, 1, 1, 1, 1]); m_ = up * .22
            for lo, hi, col in ((dn, m_ - .0, c * 1.05), (m_, up, rgb('#4b6b6c') * .9)): paint(between(on(np.stack([X, lo], 1)), on(np.stack([X, hi], 1))), .0416, col)
            paint([on([(-L * .97, .05 * L), (-L * 1.42, .34 * L), (-L * 1.24, 0)]), on([(-L * .97, -.05 * L), (-L * .97, .05 * L), (-L * 1.24, 0)]), on([(-L * .97, -.05 * L), (-L * 1.24, 0), (-L * 1.42, -.34 * L)])], .0416, c * .80); paint([on([(L * .30, .31 * L), (-L * .02, .46 * L), (-L * .22, .26 * L)])], .0416, rgb('#4b6b6c') * .7)
            paint(line(on([(L * .52, .22 * L), (L * .44, .08 * L), (L * .43, -.08 * L), (L * .50, -.22 * L)]), [.003, .005, .005, .002]), .0428, rgb('#5a3a28')); a = np.arange(7) * TAU / 6
            for r, z, col in ((.062, .0428, '#efe6cc'), (.034, .0440, '#1d2426')): e = np.stack([L * (.70 + r * np.cos(a)), L * (.045 + r * np.sin(a))], 1); paint([on([(L * .70, L * .045), e[i], e[i + 1]]) for i in range(6)], z, col)
    # the boat: strakes from the rail down to the keel, then mast, sails and stays
    t = np.linspace(0, 1, 16); cv = lambda *p: (lambda X: np.stack([np.interp(t, np.linspace(0, 1, len(X)), X[:, k]) for k in (0, 1)], 1))(pr.curve([(*a, 0) for a in p], 5)); rail = cv((-.475, 1.640), (-.25, 1.588), (.02, 1.572), (.27, 1.605), (.52, 1.715)); keel = cv((-.440, 1.505), (-.385, 1.425), (-.20, 1.392), (.10, 1.390), (.32, 1.432), (.445, 1.545), (.52, 1.708)); at = lambda v: rail + (keel - rail) * v
    for v0, v1, c in ((0, .045, '#7a4a2c'), (.045, .185, '#efe6d0'), (.185, .205, '#3a2320'), (.205, .43, '#b04a3c'), (.43, .452, '#5e2620'), (.452, .68, '#a8433a'), (.68, .70, '#5e2620'), (.70, 1, '#96392f')): paint(between(at(v1), at(v0)), .0416, c)
    paint(line([(-.010, 1.575), (-.008, 1.95), (-.006, 2.275)], [.024, .020, .012]), .0416, '#7a5232')
    def sail(foot, head, leech, luff, n, c):                 # cloths sewn one over another
        f = lambda e, v: (1 - v) ** 2 * np.array(e[0]) + 2 * v * (1 - v) * np.array(e[1]) + v * v * np.array(e[2]); E, F = (foot[0], leech, head[0]), (foot[1], luff, head[1])
        for k in range(n):
            v0, v1 = k / n, (k + 1) / n; g = np.linspace(v0, v1 - .012 * (k < n - 1), 4); paint(between([f(F, v) for v in g], [f(E, v) for v in g]), .0416, rgb(c) * (1, .90, .96, .86, .93)[k % 5])
            if k < n - 1: paint(between([f(F, v1 - .012), f(F, v1)], [f(E, v1 - .012), f(E, v1)]), .0416, rgb('#8d7a5c'))
    sail(((-.455, 1.735), (-.030, 1.700)), ((-.262, 2.250), (-.026, 2.100)), (-.440, 2.020), (-.030, 1.90), 5, '#e8dfca'); sail(((.055, 1.700), (.405, 1.728)), ((.016, 2.205), (.022, 2.207)), (.085, 1.93), (.185, 1.93), 4, '#dfc79a')
    for P, w in (([(-.475, 1.722), (-.018, 1.686)], .011), ([(-.285, 2.266), (-.016, 2.098)], .010), ([(.500, 1.712), (.26, 1.985), (.006, 2.262)], .004), ([(-.462, 1.640), (-.462, 1.722)], .004)): paint(line(P, w), .0416, '#6b4a30' if w > .005 else '#c9b27c')
    paint([[(-.002, 2.276), (-.004, 2.236), (-.150, 2.290)]], .0428, '#b9553a')
    for x0, x1, bx, wear, tone in boards:                         # every picture is cut at the gaps and takes the grain of the board it's on, so where that has flaked it has gone too
        k = len(m.P); P, C_ = [], []
        for T, z, c in pics:
            if T[..., 0].max() < x0 or T[..., 0].min() > x1: continue
            for f in (lambda V: V[..., 0] - x0, lambda V: x1 - V[..., 0]):
                if (f(T) < 0).any(): T = pr.carve(T, f); T = T[f(T).mean(1) > 0]
            d, e = T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]; T = T[np.abs(d[:, 0] * e[:, 1] - d[:, 1] * e[:, 0]) > 1e-8]; P.append(np.concatenate([T, np.full((*T.shape[:2], 1), z)], -1)); C_.append(c(T))
        P, C_ = np.concatenate(P), np.concatenate(C_); m.tris(P, np.tile((0., 0., 1.), (len(P), 3, 1)), C_ * tone / own(k), PAINT, solid=False, grain=(P[..., 1] + wear - k * .61803 % 1 * 40, P[..., 0] - bx))


def pulpit(m, rng):
    """Six panelled sides on a stem, with five steps up the back."""
    q = np.random.default_rng(17); hexa = lambda a: [(a / .866 * math.sin(k * TAU / 6), a / .866 * math.cos(k * TAU / 6)) for k in range(6)]; T = lambda c, lo=.92, hi=1.06: tint(c, q, lo, hi)
    hoop(m, hexa(.10), [(.250, 0), (.250, .075), (.243, .086), (.222, .090), (.222, .100), (.216, .112), (.200, .121), (.176, .125), (.170, .130), (.152, .134), (.118, .146), (.088, .166), (.064, .196), (.050, .226), (.050, .234), (.040, .238), (.040, .247), (.030, .256), (.018, .262)], T(WOODC), WOOD, 36); hoop(m, hexa(.10), [(.023, .25), (.020, .40), (.013, .652)], T(WOODC), WOOD, 44, across=False)          # the stem: six flat sides, as the box has
    hoop(m, hexa(.10), [(.010, .648), (.026, .651), (.036, .659), (.040, .670), (.036, .681), (.026, .689), (.020, .692), (.010, .696)], T(WOODC), WOOD, 44); hoop(m, hexa(.10), [(.012, .69), (.014, .86), (.030, .97), (.075, 1.03), (.12, 1.055)], T(WOODC), WOOD, 44, across=False)
    hoop(m, hexa(.50), [(-.42, 1.052), (.020, 1.052), (.030, 1.056), (.034, 1.064), (.030, 1.072), (.022, 1.075), (.022, 1.092), (-.02, 1.092)], T(WOODC), WOOD, 44)
    E = [(.07, .700), (.128, .700), *map(tuple, pr.curve([(.128, .700, 0), (.146, .735, 0), (.160, .815, 0), (.215, .905, 0), (.320, .962, 0), (.420, .975, 0), (.462, .990, 0), (.478, 1.012, 0)], 2)[1:, :2]), (.500, 1.018), (.590, 1.018), (.590, 1.056), (.07, 1.056)]
    for k in range(6):                                       # a bracket to every corner post, and the post's own end hanging below
        with m.at(yaw=k * 60 - 90): pr.sawn(m, E, .046, T(WOODC), WOOD, .007)
        with m.at((.62 * math.sin(k * TAU / 6), 0, .62 * math.cos(k * TAU / 6))): m.lathe([(0, .905), (.013, .909), (.019, .925), (.013, .944), (.026, .951), (.046, .978), (.046, .990), (.050, 1.002), (.050, 1.09)], T(WOODC), WOOD, 11, solid=False, crease=48)
    r = .62
    for i in range(6):
        a = math.radians(i * 60 + 120)
        with m.at((r * math.sin(a), 1.10, r * math.cos(a))): m.lathe([(.05, -.03), (.05, .05), (.032, .10), (.036, .5), (.030, .86), (.05, .92), (.05, 1.02), (0, 1.03)], WOODC, WOOD, 11, solid=False)
        if i == 3: continue                                  # the way in, with a post on either side
        with m.at((0, 1.10, 0), yaw=i * 60 + 90):
            with m.at((0, 0, r * .866)): pr.panel(m, r - .03, .92, WOODL, (0, .48, 0), rng, frame=.075, th=.035); m.box((r + .06, .06, .13), WOODC, WOOD, .015, pos=(0, .98, .01), solid=False, fine=True); m.box((r + .05, .07, .10), WOODC, WOOD, .015, pos=(0, .02, .01), solid=False, fine=True); m.quad((r / 2, .04, -.02), (-r / 2, .04, -.02), (-r / 2, .95, -.02), (r / 2, .95, -.02), WOODD, WOOD, (0, 0, -1), solid=False)
    m.box((1.1, 1.0, 1.1), WOODC, WOOD, pos=(0, 1.55, 0)); pr.drop(m); m.lathe([(.4, 0), (.4, 1.1), (0, 1.1)], WOODC, WOOD, 8); pr.drop(m)
    for k in range(5): bump(m, (.28, .05, .62), (-.74 - (4 - k) * .185, .161 + k * .186, 0))
    for k in range(-6, 7):                                   # the floor, boarded
        z0, z1 = max(k * .09 - .0435, -.56), min(k * .09 + .0435, .56); hw = min(.537, (.62 - max(abs(z0), abs(z1))) * 1.732)
        if hw > .05 and z1 > z0: m.box((2 * hw, .022, z1 - z0), T(WOODL, .84, 1.02), WOOD, 0, pos=(0, 1.104, (z0 + z1) / 2), solid=False)
    stair(m, [tint(WOODC, rng) for _ in range(2)], T)


def stair(m, cs, T, w=.29, go=.185, up=.186):
    """Five steps up along +x to the pulpit's floor, between two strings: a newel at the foot of each, a rail from it to the corner post. T: a tint of a colour."""
    nose = lambda x: up + (x + 1.62) * up / go; rail = lambda x: 2.083 + (x + .545) * up / go; a, b = -1.662, -.540; sl = math.degrees(math.atan2(up, go)); X = lambda k: -1.62 + k * go
    foot = lambda V: V - np.stack([0 * V[..., 0], .0055 * np.exp(-(V[..., 2] / .13) ** 2) * (V[..., 1] > V[..., 1].max() - .012) * (V[..., 0] < V[..., 0].min() + .16), 0 * V[..., 0]], -1)          # hollowed by feet
    for k in range(6):
        y = up * (k + 1) - (.001 if k == 5 else 0); d = .222 if k < 5 else .185; q = np.radians(np.linspace(-90, 90, 6)); E = [(.026, -.030), *[(.0145 - .0145 * C(t), -.0155 + .0145 * Sn(t)) for t in q], (.05, 0), (.12, 0), (d, 0), (d, -.030)]
        sweep(m, E, (X(k), y, -w + .016), (X(k), y, w - .016), T(WOODL), WOOD, 4, 35, foot if k < 5 else None)
        m.box((.018, up - .029, 2 * w - .034), T(WOODC, .84, .96), WOOD, 0, pos=(X(k) + .035, y - .029 - (up - .029) / 2, 0), solid=False); sweep(m, [(.012, -.044), (.027, -.044), (.027, -.029), (.012, -.029), (.0125, -.034), (.017, -.040)][::-1], (X(k), y, -w + .016), (X(k), y, w - .016), T(WOODC), WOOD)          # the riser, a small moulding under the nosing
    for s, c in zip((-1, 1), cs):
        z = s * w; lo, hi = lambda x: nose(x) - .290, lambda x: nose(x) + .040; cut = a - lo(a) * go / up
        with m.at((a, 0, z), roll=sl):                       # drawn along its own length, or the grain would run level
            pr.sawn(m, [tuple((rot(roll=-sl) @ np.array([x - a, y, 0]))[:2]) for x, y in ((a, 0), (cut, 0), (b, lo(b)), (b, hi(b)), (a, hi(a)))], .044, c, WOOD, .006)
        sweep(m, [(-.030, 0), (.030, 0), (.030, .010), (.024, .018), (-.024, .018), (-.030, .010)], (a, hi(a) - .004, z), (b, hi(b) - .004, z), T(WOODC), WOOD)
        sweep(m, [(-.019, -.030), (.019, -.030), (.020, -.021), (.0265, -.016), (.0295, -.008), (.0285, 0), (.0225, .005), (.0235, .010), (.0215, .018), (.015, .0245), (.0055, .028), (-.0055, .028), (-.015, .0245), (-.0215, .018), (-.0235, .010), (-.0225, .005), (-.0285, 0), (-.0295, -.008), (-.0265, -.016), (-.020, -.021)], (a, rail(a), z), (b, rail(b), z), T(WOODL, .80, .88), WOOD, 1, 50)
        for j in range(10):                                  # two balusters a tread
            x = a + (b - .045 - a) * (j + .75) / 10.4; y0 = hi(x) + .004; h = rail(x) - .022 - y0
            with m.at((x, y0, z)): m.lathe([(.0125, 0), (.0125, .085), (.0168, .096), (.0095, .110), (.0155, .170), (.0160, .32 * h + .04), (.0085, h - .114), (.0152, h - .099), (.0108, h - .087), (.0108, h)], T(WOODC, .88, 1.08), WOOD, 7, solid=False, crease=75)
        with m.at((-1.70, 0, z)):
            hoop(m, box4(.040, .040), [(.014, 0), (.014, .100), (.010, .112), (.002, .118), (0, .118)], T(WOODC), WOOD, 44); m.box((.080, 1.045, .080), c, WOOD, .009, pos=(0, .5225, 0), solid=False, fine=True)
            hoop(m, box4(.040, .040), [(-.004, .995), (.004, .998), (.007, 1.004), (.004, 1.010), (-.004, 1.013)], T(WOODC), WOOD, 50); hoop(m, box4(.040, .040), [(-.006, 1.036), (.004, 1.038), (.007, 1.050), (.016, 1.060), (.018, 1.064), (.018, 1.074), (.012, 1.081), (-.006, 1.086)], T(WOODC), WOOD, 44, (0, 1))
            m.lathe([(.034, 1.083), (.034, 1.089), (.019, 1.101), (.019, 1.109), *[(.039 * C(t), 1.142 + .036 * Sn(t)) for t in np.radians([-56, -28, 0, 28, 56])], (.0125, 1.177), (.0095, 1.187), (0, 1.192)], T(WOODC), WOOD, 16, solid=False, crease=50)
        with m.at((-.537, 0, s * .31)): m.box((.096, .345, .096), T(WOODC), WOOD, .010, pos=(0, 1.175, 0), solid=False, fine=True)          # the post stays square where the string runs into it


def fallen(m, rng, r=1.9):
    """Where a piece of roof came down: tiles, a snapped rafter, laths."""
    T = []
    for i in range(74):
        a, d = rng.uniform(0, TAU), r * abs(rng.normal(0, .42)); rng.random(); whole = rng.random() < .45; l = .38 if whole else rng.uniform(.12, .26)
        T.append((d, (d * C(a), 0, d * Sn(a) * .8), rng.uniform(0, 360), 90 + (rng.normal(90, 13) - 90) * .35, rng.normal(0, 16) * .35, rng.random() < .55, l, tint(TERRA2, rng, .62, 1.12)))
    j0 = len(m.P)
    pr.beam(m, (-1.5, .075, -.7), (.75, .253, .55), .15, .17, WOODD, rng); pr.beam(m, (.2, .08, 1.0), (1.55, .10, -.55), .13, .15, WOODD, rng)
    for i in range(7): a = rng.uniform(0, TAU); q = np.array([rng.normal(0, .8), .012, rng.normal(0, .6)]); pr.beam(m, q - (.5 * C(a), 0, .5 * Sn(a)), q + (.5 * C(a), rng.uniform(.0, .20) * (rng.random() < .6), .5 * Sn(a)), .035, .018, WOODL, rng)
    # the tiles are let fall one by one, and each lies on whatever it meets first: the timbers, or those before it
    b = np.array([(x, y, 14 - x - y) for x in range(15) for y in range(15 - x)], float) / 14; o = m.point((0, -.04, 0)); top = np.full((400, 400), o[1])
    def under(P, b=b):
        q = np.einsum('qk,tkj->tqj', b, P).reshape(-1, 3); k = np.clip(((q[:, [0, 2]] - o[[0, 2]]) / .02 + 200).astype(int), 0, 399); lo, hi = np.full((400, 400), 9e9), np.full((400, 400), -9e9); np.minimum.at(lo, (k[:, 0], k[:, 1]), q[:, 1]); np.maximum.at(hi, (k[:, 0], k[:, 1]), q[:, 1]); return lo, hi
    near = np.concatenate([p for p in m.P if len(p) and (np.abs(p.reshape(-1, 3).mean(0) - o) < (5, 3, 5)).all()]); near = near[(near[..., [0, 2]].max(1) > o[[0, 2]] - 3).all(1) & (near[..., [0, 2]].min(1) < o[[0, 2]] + 3).all(1) & (near[..., 1].max(1) > o[1] + .012) & (near[..., 1].max(1) < o[1] + 1.8)]
    s = np.linalg.norm(near - np.roll(near, 1, 1), axis=2).max(1); fine = np.array([(x, y, 90 - x - y) for x in range(91) for y in range(91 - x)], float) / 90
    for q in [near[s <= .2], *near[s > .2][:, None]]: top = np.maximum(top, under(q, b if len(q) != 1 else fine)[1]) if len(q) else top
    g = np.random.default_rng(74)
    for d, at, yaw, pitch, roll, back, l, c in T:
        with m.at(at, yaw=yaw, pitch=-pitch if back else pitch, roll=roll): m.lathe([(.087, 0), (.100, l), (.084, l), (.071, 0), (.087, 0)], c, STONE, 9, arc=165, solid=False)
        best = 9e9
        for x, z in [(0, 0), *g.normal(0, .22, (14, 2))]:          # it slides about till it hovers over nothing much
            P = m.P[-1] + (x, 0, z); a, b_ = under(P); w = a < 9e8; u = (top - a)[w].max() - .003; k = u + a[w].mean() + 2 * (a[w] + u - top[w]).mean() + .12 * math.hypot(x, z)
            if k < best: best, up, lo, hi, Q = k, u, a, b_, P
        if up + hi.max() > o[1] + .30: [getattr(m, k).pop() for k in 'PNCKSG']; continue          # that one rolled away
        m.P[-1] = Q + (0, up, 0); top = np.maximum(top, np.where(hi > -9e8, hi + up, -9e9))


def door_leaf(m, w, spring, r, rng, color, side):
    """Half of a round-headed door. Hinge at x = 0, runs to x = side*w; its inner edge is the tall one."""
    n = 5
    for i in range(n):
        x0, x1 = w * i / n + .003, w * (i + 1) / n - .003; hh = lambda x: spring + math.sqrt(max(r * r - (r - x) ** 2, 0)) - .03
        c = tint(color, rng, .82, 1.1); a, b = side * x0, side * x1
        for z, s in ((.035, 1), (-.035, -1)):
            q = np.linspace(x0, x1, 4)
            for u, v in zip(q, q[1:]): m.quad((side * u, .03, z), (side * v, .03, z), (side * v, hh(v), z), (side * u, hh(u), z), c, PAINT, (0, 0, s), solid=False)
        m.quad((b, .03, -.035), (b, .03, .035), (b, hh(x1), .035), (b, hh(x1), -.035), c * .7, WOOD, (side, 0, 0), solid=False)
        m.quad((a, .03, -.035), (a, .03, .035), (a, hh(x0), .035), (a, hh(x0), -.035), c * .7, WOOD, (-side, 0, 0), solid=False)
    m.box((w, spring, .07), color, WOOD, pos=(side * w / 2, spring / 2, 0)); pr.drop(m)
    for y in (.45, 1.35, 2.25):
        for z in (.046, -.046):
            m.box((w * .84, .075, .014), IRONB, METAL, .004, pos=(side * w * .42, y, z), solid=False, fine=True)
            for k in range(4): pr.nail(m, (side * w * (.12 + k * .2), y, z + math.copysign(.006, z)), 2, math.copysign(1, z), .015)
            with m.at((side * w * .86, y, z), pitch=90): m.lathe([(.034, -.006), (.05, -.006), (.05, .006), (.034, .006), (.034, -.006)], IRONB, METAL, 12, solid=False)
    for z in (.06, -.06): m.tube([(side * (w - .10) + .055 * C(t), 1.12 + .055 * Sn(t), z) for t in np.linspace(0, TAU, 15)], .009, IRONB, METAL, 6, solid=False)


def numeral(m, ch, h, z, ink='#2a2019'):
    """A figure painted with a flat brush: heavy down, light across."""
    a = lambda t0, t1, x, y, rx, ry, n=22: [(x + rx * math.cos(t), y + ry * math.sin(t)) for t in np.radians(np.linspace(t0, t1, n))]
    line = lambda *p: [tuple(np.array(p[i]) * (1 - t) + np.array(p[i + 1]) * t) for i in range(len(p) - 1) for t in np.linspace(0, 1, 7)[(i > 0):]]
    for P in {'0': [a(0, 360, 0, 0, .25, .46, 40)], '1': [line((-.15, .27), (.01, .44)), line((.02, .48), (.02, -.46)), line((-.15, -.46), (.19, -.46))], '2': [a(165, -38, 0, .23, .24, .25) + line((.15, .02), (-.25, -.44)), line((-.25, -.44), (.27, -.44)), line((.27, -.44), (.29, -.32))],
              '4': [line((.10, .46), (-.28, -.17), (.30, -.17)), line((.10, .48), (.10, -.47))], '6': [a(62, 180, .04, .02, .30, .44) + a(180, 520, .0, -.20, .26, .25, 34)], '9': [a(242, 360, -.04, -.02, .30, .44) + a(0, 340, .0, .20, .26, .25, 34)],
              '7': [line((-.25, .30), (-.25, .44), (.27, .44)), line((.26, .44), (-.07, -.47))], '8': [a(0, 360, 0, .24, .18, .22, 36), a(0, 360, 0, -.23, .24, .235, 36)]}[ch]:
        P = np.array(P); d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; w = .024 + .052 * np.abs(d[:, 1]) ** 1.6; n = np.column_stack([-d[:, 1], d[:, 0]]) * w[:, None]
        A, B = (np.column_stack([(P + s * n) * h, np.full(len(P), z)]) for s in (1, -1)); T = np.concatenate([np.stack([B[:-1], B[1:], A[1:]], 1), np.stack([B[:-1], A[1:], A[:-1]], 1)])
        up = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])[:, 2] < 0; T[up] = T[up][:, ::-1]; m.tris(T, [[(0, 0, 1)] * 3] * len(T), ink, PLAIN, solid=False)


GLYPHS = {'A': '0,0 .27,1 .56,0|.10,.36 .46,.38', 'B': '.04,0 .04,1 .34,.94 .40,.74 .28,.54 .05,.52|.28,.54 .47,.36 .42,.08 .04,0', 'C': '.50,.82 .36,.99 .14,.92 .02,.62 .04,.28 .18,.03 .38,.02 .52,.20', 'D': '.04,0 .04,1 .28,.95 .48,.68 .47,.30 .28,.04 .04,0', 'E': '.46,.98 .04,1 .04,0 .48,.02|.05,.52 .38,.54',
          'G': '.50,.82 .36,.99 .14,.92 .02,.62 .04,.26 .20,.02 .42,.06 .50,.24 .50,.44 .30,.44', 'H': '.04,0 .04,1|.48,0 .48,1|.04,.52 .48,.50', 'I': '.12,0 .12,1', 'K': '.04,0 .04,1|.46,1 .06,.46 .48,0', 'L': '.04,1 .04,0 .44,.02', 'M': '.02,0 .08,1 .32,.36 .56,1 .62,0', 'N': '.04,0 .04,1 .46,.02 .47,1', 'O': '.26,1 .06,.80 .01,.48 .08,.16 .26,0 .44,.16 .51,.50 .45,.82 .26,1 .20,.99',
          'P': '.04,0 .04,1 .34,.95 .43,.74 .32,.52 .05,.48', 'R': '.04,0 .04,1 .34,.95 .42,.76 .30,.54 .05,.50|.24,.52 .48,0', 'S': '.44,.86 .28,1 .08,.90 .06,.70 .24,.54 .44,.38 .44,.14 .26,0 .02,.12', 'T': '.0,.98 .50,1|.25,.99 .24,0', 'U': '.03,1 .04,.26 .18,.01 .38,.03 .48,.28 .48,1', 'V': '0,1 .24,0 .50,1', 'W': '0,1 .15,0 .32,.66 .49,0 .66,1', 'Y': '0,1 .24,.50 .50,1|.24,.50 .23,0',
          '9': '.44,.70 .30,.52 .08,.58 .03,.80 .18,1 .38,.94 .44,.70 .40,.0', '6': '.38,1 .12,.70 .03,.34 .12,.04 .34,.02 .45,.24 .36,.46 .10,.42', '7': '0,.98 .46,1 .16,0', "'": '.06,1 .03,.80', '!': '.10,1 .08,.34|.075,.06 .08,0', '?': '.02,.80 .14,.98 .32,.98 .42,.80 .36,.62 .22,.50 .20,.30|.195,.06 .20,0', 'F': '.46,.98 .04,1 .04,0|.05,.52 .36,.54'}


def ringers(m):
    """What the bell ringers kept at the foot of the tower, on the wall by the door (z = 0, facing +z): their rules, their pegs, the spare rope, somewhere to sit and argue."""
    rng = np.random.default_rng(1874); O = dict(solid=False, fine=True); g, c = '#2d4a3f', '#e8d9ae'
    with m.at((-.62, 1.62, 0), roll=1.2):
        m.box((.86, .60, .024), g, PAINT, .003, pos=(0, 0, .016), **O)
        for x, y, w, h in ((0, .306, .92, .036), (0, -.306, .92, .036), (-.442, 0, .036, .60), (.442, 0, .036, .60)): m.box((w, h, .040), pr.OAK, WOOD, .006, pos=(x, y, .020), **O)
        col = lambda V: rgb(c) * (.82 + .3 * noise(V * 9))[..., None]
        for text, y, h in (('RINGERS', .125, .105), ('ONE PULL EACH', -.030, .062), ('SMALLEST FIRST', -.135, .062), ('NO SOUP', -.240, .062)): pr.lettered(m, text, 0, y, h, col, .0300, gap=.18, thick=1.15)
        m.box((.52, .004, .001), c, PLAIN, 0, pos=(0, .092, .0290), **O)
    with m.at((.72, 1.52, 0)): pr.pegs(m, rng, 1.1, 5)
    with m.at((-.10, .045, .26)):                              # a plank on two boards, pegged through
        m.box((1.55, .045, .30), pr.OAK, WOOD, .010, pos=(0, .43, 0), fine=True)
        for k in (-1, 1):
            m.box((.045, .41, .25), pr.OAK, WOOD, .006, pos=(k * .56, .205, 0), **O); m.box((.050, .003, .10), '#8a5f36', WOOD, 0, pos=(k * .56, .4535, 0), **O)
        m.box((1.10, .075, .028), pr.OAK, WOOD, .006, pos=(0, .27, 0), **O)
    with m.at((1.36, .045, .42), yaw=40): pr.ropecoil(m, .24, 5, .030, rng)


def chalk(m, text, h, rng, color, room=9.0):
    """Block letters by a child with a lump of chalk, along +x from the origin and flat against z = 0."""
    x, out = 0.0, []
    for ch in text:
        if ch == ' ': x += .42; continue
        dx, dy, lean, big = rng.normal(0, .02), rng.normal(0, .05), rng.normal(0, .07), rng.uniform(.90, 1.12); wide = 0
        for s in GLYPHS[ch].split('|'):
            P = np.array([[float(q) for q in p.split(',')] for p in s.split()]); wide = max(wide, P[:, 0].max()); P = np.asarray(pr.curve([(a, b, 0) for a, b in P], 5))[:, :2] * big if len(P) > 4 else np.concatenate([np.linspace(P[i], P[i + 1], 9)[(i > 0):] for i in range(len(P) - 1)]) * big
            P = P + [dx, dy] + np.column_stack([P[:, 1] * lean, 0 * P[:, 0]]) + rng.normal(0, .008, P.shape); out.append(P + [x, 0])
        x += wide * big + .20
    k = h * min(1.0, room / (x * h))
    for P in out:
        P = P * k; d = np.gradient(P, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; n = np.column_stack([-d[:, 1], d[:, 0]])
        for s, w in ((-.36, .30), (.02, .34), (.40, .26)):                    # three grains of the lump, and where each of them skipped
            r = k * .075; mid = P + n * (r * s + rng.normal(0, r * .07, len(P)))[:, None]; hw = r * w * rng.uniform(.35, 1.15, len(P))[:, None]
            A, B = (np.column_stack([mid + q * n * hw, np.zeros(len(P))]) for q in (1, -1)); keep = rng.random(len(P) - 1) > (.10 if abs(s) < .1 else .24)
            T = np.concatenate([np.stack([B[:-1], B[1:], A[1:]], 1)[keep], np.stack([B[:-1], A[1:], A[:-1]], 1)[keep]]); up = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])[:, 2] < 0; T[up] = T[up][:, ::-1]
            m.tris(T, [[(0, 0, 1)] * 3] * len(T), color, PLAIN, solid=False)


def step_stone(m, n, rng):
    """A stone let into the stair wall: how many steps so far."""
    m.box((.40, .27, .05), pr.tint(STN, rng, .95, 1.1), STONE, .012, pos=(0, 0, .008), solid=False, fine=True); r = [(-.172, -.107), (.172, -.107), (.172, .107), (-.172, .107), (-.172, -.107)]
    for a, b in zip(r, r[1:]): m.tube([(*a, .033), (*b, .033)], .0035, '#5d5648', STONE, 4, solid=False)
    for i, ch in enumerate(str(n)):
        with m.at(((i - .5) * .125, 0, 0)): numeral(m, ch, .150, .0345, '#3b352b')


def clock_works(m, y):
    """The movement they drive, in an iron frame on the belfry floor at y: two barrels, their wheels, and the pinions between."""
    I = pr.IRONB
    for z in (-.33, .25): m.box((1.34, .09, .11), WOODD, WOOD, .012, pos=(.07, y + .045, z), solid=False, fine=True)
    for x in (-.52, .66):
        for z in (-.33, .25): m.box((.045, .62, .045), I, METAL, .006, pos=(x, y + .40, z), solid=False, fine=True)
        for h in (.13, .69): m.box((.045, .045, .62), I, METAL, .006, pos=(x, y + h, -.04), solid=False, fine=True)
    for z in (-.33, .25):
        for h in (.13, .42, .69): m.box((1.20, .045, .035), I, METAL, .006, pos=(.07, y + h, z), solid=False, fine=True)
    def axle(x, h, parts):
        with m.at((x, y + h, 0), pitch=90):
            m.lathe([(0, -.37), (.014, -.37), (.014, .29), (0, .29)], pr.IRONL, METAL, 10, solid=False)
            for r, w, k, at in parts:
                if k: pr.gear(m, r, w, k, (0, at, 0))
                else: m.lathe([(0, at - w / 2), (r + .012, at - w / 2), (r + .012, at - w / 2 + .012), (r, at - w / 2 + .014), (r, at + w / 2 - .014), (r + .012, at + w / 2 - .012), (r + .012, at + w / 2), (0, at + w / 2)], '#6f4b2c', WOOD, 22, solid=False)
    axle(-.24, .42, ((.085, .30, 0, -.06), (.20, .022, 44, .15))); axle(.45, .42, ((.085, .30, 0, -.10), (.17, .022, 38, .15)))          # the hours, and the strike, which a fan keeps from running away
    axle(.55, .625, ((.055, .030, 12, .15),)); [m.box(q, pr.BRASS, METAL, 0, pos=(.55, y + .625, -.05), solid=False) for q in ((.24, .010, .11), (.010, .24, .11))]
    for x, z0, z1, n in ((-.24, .02, -.06, 4), (.45, .035, -.10, 9)): t = np.linspace(0, 2 * math.pi * n, 15 * n + 1); m.tube(np.stack([x - .092 * np.cos(t), y + .42 + .092 * np.sin(t), z1 + (z0 - z1) * t / t[-1]], 1), .007, '#8d7a58', LAID, 5, solid=False)          # what line is still wound on: one had nearly run out
    axle(.02, .42, ((.055, .030, 12, .15), (.168, .018, 30, -.245))); axle(.20, .56, ((.056, .022, 10, -.245), (.138, .016, 28, .19)))
    # what makes it a clock and not a weight falling: the last wheel, thirty hooked teeth, let go one at a time by the pallets on the pendulum
    axle(.33, .69, ((.040, .022, 8, .19),))
    with m.at((.33, y + .69, -.36), pitch=90):
        m.lathe([(.080, -.006), (.092, -.006), (.092, .006), (.080, .006), (.080, -.006)], pr.BRASS, METAL, 30, solid=False); [m.box((.165, .008, .012), pr.BRASS, METAL, 0, pos=(0, 0, 0), solid=False) if k == 0 else [h_ := m.at(yaw=90), h_.__enter__(), m.box((.165, .008, .012), pr.BRASS, METAL, 0, solid=False), h_.__exit__(None, None, None)] for k in range(2)]
        q = np.arange(30) * 2 * math.pi / 30; e = lambda r, a, h: np.stack([r * np.cos(a), a * 0 + h, r * np.sin(a)], -1); m.tris(np.concatenate([np.stack([e(.091, q, .005), e(.091, q + .11, .005), e(.110, q + .13, .005)], 1), np.stack([e(.091, q, -.005), e(.110, q + .13, -.005), e(.091, q + .11, -.005)], 1)]), np.repeat(np.repeat([[(0., 1., 0.)], [(0., -1., 0.)]], 30, 0), 3, 1), pr.BRASS, METAL, solid=False)
    m.tube([(.253, y + .775, -.36), (.27, y + .825, -.36), (.33, y + .835, -.36), (.39, y + .825, -.36), (.407, y + .775, -.36)], .007, pr.IRONL, METAL, 6, solid=False); m.box((.04, .05, .10), I, METAL, .005, pos=(.33, y + .875, -.385), solid=False, fine=True); m.tube([(.33, y + .835, -.36), (.33, y + .80, -.386), (.33, y + .57, -.388), (.33, y + .56, -.412)], .005, pr.IRONL, METAL, 6, solid=False);          # what the pendulum hangs from, and the crutch that carries the beat to it
    m.box((.04, .10, .05), I, METAL, .005, pos=(.33, y + .85, -.35), solid=False, fine=True); m.box((.045, .20, .035), I, METAL, .006, pos=(.33, y + .79, -.325), solid=False, fine=True)
    m.box((.30, .014, .09), '#120e0b', WOOD, 0, pos=(.33, y - .004, -.41), solid=False); m.box((.022, 1.52, .010), '#8a6a45', WOOD, .002, pos=(.33, y + .10, -.41), solid=False, fine=True)          # it hangs through a slot in the floor
    with m.at((.33, y - .62, -.41), pitch=90): m.lathe([(0, -.045), (.06, -.040), (.120, -.018), (.140, 0), (.120, .018), (.06, .040), (0, .045)], pr.IRONB, METAL, 30, solid=False)
    m.tube([(.33, y - .80, -.41), (.33, y - .66, -.41)], .006, pr.BRASS, METAL, 6, solid=False)
    m.box((1.30, .74, .66), I, METAL, pos=(.07, y + .37, -.04)); pr.drop(m)


def clock_rods(m, y, wall):
    """From the movement on the belfry floor at y down to the two faces: a rod in the well, a level one across the stair to each wall, over your head, and one down the wall to the back of the hands."""
    I, L = pr.IRONB, pr.IRONL; rod = lambda a, b, r=.0125: m.tube([a, b], r, L, METAL, 8, solid=False); x, z = .02, .365
    def bevel(p, s=.055):
        m.box((s * 2, s * 2, s * 2), I, METAL, .010, pos=p, solid=False, fine=True)
    rod((x, y + .42, .27), (x, y + .42, z)); bevel((x, y + .42, z)); m.lathe([(.020, 0), (.045, 0), (.045, .012), (.020, .014)], I, METAL, 16, solid=False); m.P[-1] = m.P[-1] + m.stack[-1][0] @ np.array([x, y, z])
    lo, hi = 13.9, 14.9; rod((x, y + .42, z), (x, lo, z)); bevel((x, hi, z)); bevel((x, lo, z))
    for (bx, bz), h, foot in (((x, wall - .10), lo, 12.90), ((-wall + .10, x), hi, 12.98)):
        a, b = np.array([x, h, z]), np.array([bx, h, bz]); rod(tuple(a), tuple(b)); bevel(tuple(b), .045); rod(tuple(b), (bx, foot, bz)); n = np.array([0, 0, 1.]) if bz > 1 else np.array([-1., 0, 0])
        m.box((.20, .20, .11) if bz > 1 else (.11, .20, .20), I, METAL, .010, pos=(bx + n[0] * .030, foot, bz + n[2] * .030), solid=False, fine=True)          # behind the hands
        m.box((.05, .24, .012) if bz > 1 else (.012, .24, .05), I, METAL, .003, pos=(bx + n[0] * .095, h, bz + n[2] * .095), solid=False, fine=True); c = b + n * .07; m.box((.03, .03, .08) if bz > 1 else (.08, .03, .03), I, METAL, .004, pos=tuple(c), solid=False, fine=True)
        k = a + (b - a) * .5; m.tube([(k[0], h, k[2]), (k[0], h + .001, k[2])], .02, I, METAL, 8, solid=False)


def clock_weights(m, y, rng):
    """What drove the clock: two iron weights on lines from pulleys under the belfry floor at y. One had run nearly down."""
    for x, z, low, h, r in ((-.42, -.06, 2.35, .92, .135), (.267, -.10, 10.4, .66, .115)):
        with m.at((x, 0, z), yaw=float(rng.uniform(-20, 20)) * .2):
            m.box((.30, .06, .16), pr.IRONB, METAL, .008, pos=(0, y - .03, 0), solid=False); m.box((.050, .014, .060), '#120e0b', WOOD, 0, pos=(.098, y + .196, 0), solid=False)          # and a hole in the floor, up to the drum
            for s in (-1, 1): m.box((.05, .26, .012), pr.IRONB, METAL, .003, pos=(0, y - .17, s * .045), solid=False)
            with m.at((0, y - .24, 0), pitch=90): m.lathe([(0, -.022), (.105, -.022), (.110, -.018), (.094, -.006), (.094, .006), (.110, .018), (.105, .022), (0, .022)], '#6f4b2c', METAL, 22, solid=False); m.lathe([(0, -.06), (.016, -.06), (.016, .06), (0, .06)], pr.IRONB, METAL, 8, solid=False)
            m.tube([(-.098, low + h + .10, 0), (-.098, (low + y) / 2 + .003, .004), (-.098, y - .24, 0)], .007, '#8d7a58', LAID, 6, solid=False); m.tube([(.098, y - .24, 0), (.098, y + .62, 0)], .007, '#8d7a58', LAID, 6, solid=False); m.tube([(.098 * math.cos(a), y - .24 + .098 * math.sin(a), 0) for a in np.linspace(math.pi, 0, 11)], .007, '#8d7a58', LAID, 6, solid=False)
            with m.at((-.098, low, 0)):
                m.lathe([(0, 0), (r - .02, 0), (r, .015), (r, .05), (r - .008, .06), (r - .008, h - .10), (r, h - .09), (r, h - .05), (r - .03, h - .02), (.03, h), (0, h)], "#43413d", METAL, 24, solid=False); m.tube(pr.loop(.036, 15, 'xy', (0, h + .036, 0)), .010, pr.IRONB, METAL, 7, solid=False)
                m.tube([(0, h + .075, 0), (.012, h + .10, .008), (0, h + .13, .012), (-.012, h + .115, 0), (0, h + .10, -.010)], .008, '#8d7a58', LAID, 6, solid=False)
        

def banner(m, c, w=.98):
    """The boatmen's banner, hung from its pole along y = 0: a stitched fish over two waves, a gold border and a fringe. Everything on it follows the folds."""
    low = lambda u: 1.55 + .30 * np.abs(np.sin(u * math.pi * 1.5))
    def on(x, y, lift=0.0):
        x, y = np.asarray(x, float), np.asarray(y, float); u = np.clip(x / w + .5, 0, 1); v = y / low(u); return np.stack([x, -y, .06 + .035 * np.sin(u * 15 + v * 2) * (.25 + v) + lift], -1)
    o = dict(solid=False); pale, gold = '#e3d8bd', '#c89b45'
    m.grid(lambda u, v: on((u - .5) * w, v * low(u)), 36, 18, c, CLOTH, True, **o)
    m.grid(lambda u, v: on((u - .5) * w, .055 * (v - .5) + .02, .012 * np.sin(v * math.pi) + .004), 36, 3, c, CLOTH, True, **o)                       # turned over the pole and sewn
    for s in (-1, 1): m.grid(lambda u, v, s=s: on(s * (w / 2 - .012 - .026 * u), .05 + v * (low(.5 + s * .48) - .075), .004), 2, 24, gold, CLOTH, True, **o)
    m.grid(lambda u, v: on((u - .5) * (w - .024), low(u) - .014 - .026 * v, .004), 60, 2, gold, CLOTH, True, **o)
    for x in np.linspace(-w / 2 + .008, w / 2 - .008, 64): y = float(low(x / w + .5)); m.tube(on([x, x + .002, x], [y - .012, y + .028, y + .062], .001), .0042, gold, CLOTH, 4, **o)
    cy = .62; half = lambda u: .128 * np.sin(np.clip(u, 0, 1) ** .72 * math.pi) ** .85 + .012 * u          # head at u = 0
    X = lambda u: -.335 + .53 * u
    m.grid(lambda u, v: on(X(u), cy + (v - .5) * 2 * half(u), .006), 26, 8, pale, CLOTH, True, **o)
    for s in (-1, 1): m.grid(lambda u, v, s=s: on(.185 + .165 * u - .03 * v * u, cy + s * (.010 * (1 - u) + u * (.018 + .125 * v) + .010 * v), .0065), 8, 5, pale, CLOTH, True, **o)          # the tail
    m.grid(lambda u, v: on(-.13 + .22 * u + .045 * v, cy - .118 + .012 * u - .075 * v * np.sin(np.clip(u * .9 + .1, 0, 1) * math.pi) ** .6, .0055), 10, 3, gold, CLOTH, True, **o); m.grid(lambda u, v: on(-.03 + .12 * u + .04 * v, cy + .112 - .010 * u + .055 * v * np.sin(np.clip(u * .9 + .1, 0, 1) * math.pi) ** .6, .0055), 8, 3, gold, CLOTH, True, **o)
    line = lambda x, y, k=.0036, q=c: m.tube(on(x, y, .0085), k, q, CLOTH, 5, **o); a = np.linspace(-1, 1, 9)
    line(-.205 + .030 * (1 - a * a), cy + a * .100)                                                       # the gill
    for i, x in enumerate(np.arange(-.135, .15, .047)):                                                 # scales, a row of stitched crescents each
        hh = float(half(np.array((x + .335) / .53))); n = max(1, int(hh / .030)); off = (i % 2) * .5
        for k in range(-n, n + 1):
            y = (k + off) * .044
            if abs(y) + .020 < hh: line(x + .017 * (1 - a * a), cy + y + a * .021, .0026)
    t = np.linspace(0, TAU, 13); m.grid(lambda u, v: on(-.262 + .017 * v * np.cos(u * TAU), cy - .030 + .017 * v * np.sin(u * TAU), .0085), 12, 2, '#22262c', CLOTH, True, **o); line(-.262 + .021 * np.cos(t), cy - .030 + .021 * np.sin(t), .0030, gold)
    line([-.330, -.312, -.292], [cy + .012, cy + .022, cy + .020], .003)
    for y in (1.02, 1.14):
        x = np.linspace(-.36, .36, 49); m.grid(lambda u, v, y=y: on((u - .5) * .72, y + .030 * np.sin(u * TAU * 3.5) + (v - .5) * .034 * (.35 + .65 * np.sin(u * math.pi)), .005), 48, 2, pale, CLOTH, True, **o)


def inside(m, L, D, H, rise, wins, rng, hull, T=.5):
    flags(m, L - .9, D - .9, rng)
    band = (('#8c4a38', 0, 1.18), ('#d9b36a', 1.18, 1.235), ('#8c4a38', 1.265, 1.285))                      # a painted dado, limewash above
    for s in (1, -1):
        with m.at((0, 0, 0), yaw=0 if s > 0 else 180), m.at((-L / 2 + T, 0, -D / 2 + T + .002)):
            lo, hi = (-.10, L - T * 2) if s > 0 else (0, L - T * 2 + .10); n = lo if s > 0 else hi - .10          # the west wall is thinner: the corner goes that much further
            m.quad((n, 0, -.0005), (n + .10, 0, -.0005), (n + .10, 6.6, -.0005), (n, 6.6, -.0005), CHALK, PLASTER, (0, 0, 1), solid=False)
            for c, a, b in band: m.quad((lo, a, 0), (hi, a, 0), (hi, b, 0), (lo, b, 0), c, PLASTER, (0, 0, 1), solid=False)
            m.box((hi - lo, .16, .07), STN2, STONE, .02, pos=((lo + hi) / 2, .10, .02), solid=False)
            for x in wins:                                                                              # stone round each window, inside too
                x = x - T
                m.box((1.55, .115, .16), STN, STONE, .025, pos=(x, 1.6545, .05), solid=False)
                for k in (-1, 1): m.box((.15, 2.95, .06), STN, STONE, .02, pos=(x + k * .685, 3.16, .012), solid=False)
                pr.arch(m, x, 4.6, .6, .6, 9, .16, -.02, .045, STN, CHALK, rng, .014)
    e = D / 2 - T
    for x, yaw, runs in ((-L / 2 + .404, 90, [(-e, e)]), (L / 2 - T - .004, -90, [(-e, -1.02), (1.02, e)])):      # and round both ends, up to the door
        with m.at((x, 0, 0), yaw=yaw):
            for u, v in runs:
                for c, a, b in band: m.quad((u, a, 0), (v, a, 0), (v, b, 0), (u, b, 0), c, PLASTER, (0, 0, 1), solid=False)
                m.box((v - u, .16, .07), STN2, STONE, .02, pos=((u + v) / 2, .10, .02), solid=False)
    for k in range(7):                                                                                  # plaster gone, the stones showing
        s, x, y = rng.choice([-1, 1]), rng.uniform(-L / 2 + 1, L / 2 - 1), rng.uniform(1.5, H - .8)
        if min(abs(abs(x) - abs(w - L / 2)) for w in wins) < 1.75: continue
        with m.at((x, y, s * (D / 2 - T)), yaw=180 if s > 0 else 0): pr.fallen(m, CHALK, rng, rng.uniform(.55, .95), rng.uniform(.35, .60), True)
    with m.at((-L / 2 + .372, -.25, 0), yaw=90, scale=1.45): reredos(m, rng)
    with m.at((-L / 2 + 3.6, .04, -3.1), yaw=8): pulpit(m, rng)
    with m.at((0, H + .02, 0)): vessel(m, rng, hull)
    m.fall = copy.deepcopy(rng); fallen(Mesh(), rng, 1.6)          # it falls when the pews are in: see town.py
    with m.at((-L / 2 + 4.7, 2.35, -D / 2 + .53)):                                                       # the numbers of the last hymns
        m.box((.52, .92, .035), '#33291f', WOOD, .008, solid=False, fine=True); pr.frame(m, .56, .96, WOODC, .05, .045); m.box((.62, .08, .06), WOODC, WOOD, .015, pos=(0, .53, .01), solid=False)
        for k, t in enumerate(('217', '40', '88')):
            for j, ch in enumerate(t):
                with m.at(((j - (len(t) - 1) / 2) * .118 + rng.normal(0, .0015), .26 - k * .27, .023), roll=rng.normal(0, 1.1)): m.box((.106, .172, .004), tint('#e6dcc0', rng, .84, 1.05), PLAIN, .001, solid=False, fine=True); numeral(m, ch, .118, .0028)
            for y, d in ((-.094, .020), (.092, .014)): m.box((.44, d, .016), WOODC, WOOD, .003, pos=(0, .26 - k * .27 + y, .026), solid=False, fine=True)          # the cards stand in a rail
    for k, (x, c, e) in enumerate(((-3.2 + L / 2 - 2.0, '#3f6f8f', 0), )):                                # the guild's banner
        with m.at((x - L / 2 + 2.0, 3.75, D / 2 - .56), yaw=180):
            m.tube([(-.55, .02, .06), (.55, .02, .06)], .018, WOODC, WOOD, 7, solid=False); [m.tube([(q * .40, .06, -.07), (q * .40, .05, .02), (q * .40, -.004, .06), (q * .40, .015, .088)], .009, IRONB, METAL, 6, solid=False) for q in (-1, 1)]; [m.ball(.032, GOLD, METAL, pos=(q * .56, .02, .06), seg=8, rings=5, solid=False) for q in (-1, 1)]
            j = len(m.P); banner(m, c); m.woven(j)


def gate(m, W, D, rng, tiles=True):
    """A gate over the head of the stairs. x = 0 is the middle of the way through, W wide; z = 0 the middle of its thickness."""
    P, R, sp = 1.05, W / 2, 2.65; T = W / 2 + P; top = sp + R + .95
    for s in (-1, 1):
        x = s * (W / 2 + P / 2)
        m.box((P, top, D), '#c98a72', PLASTER, 0, pos=(x, top / 2, 0))          # sharp, for the wall over the arch goes on from it: a rounded edge would leave a groove
        m.box((P + .14, .63, D + .14), STN2, STONE, .05, pos=(x, .305, 0), solid=False)
        m.box((P + .16, .20, D + .16), STN, STONE, .05, pos=(x, sp - .06, 0), solid=False); m.box((P + .08, .08, D + .08), STN, STONE, .02, pos=(x, sp - .20, 0), solid=False)
        y, k = .66, 0
        while y < top - .5:
            if abs(y + .17 - sp + .1) > .32:
                for zz in (-1, 1): m.box((.50 if k % 2 else .32, .33, .32 if k % 2 else .50), tint(STN, rng, .88, 1.08), STONE, .03, pos=(s * (T - (.25 if k % 2 else .16) + .03), y + .17, zz * (D / 2 - (.16 if k % 2 else .25) + .03)), solid=False)
            y += .365; k += 1
    n = 24; q = np.linspace(math.pi, 0, n + 1)                                                        # wall over the arch
    for a, b in zip(q, q[1:]):
        A, B = (R * math.cos(a), sp + R * math.sin(a)), (R * math.cos(b), sp + R * math.sin(b))
        for z in (D / 2, -D / 2): m.quad((A[0], A[1], z), (B[0], B[1], z), (B[0], top, z), (A[0], top, z), '#c98a72', PLASTER, (0, 0, np.sign(z)))
        m.quad((A[0], A[1], D / 2), (B[0], B[1], D / 2), (B[0], B[1], -D / 2), (A[0], A[1], -D / 2), CHALK, PLASTER, (0, -1, 0)); pr.point_out(m, m.point((0, 99, 0))) if False else None
    k = 17
    for i in range(k):                                                                                 # cut stones, right through
        a = math.pi * (i + .5) / k; key = i == k // 2; h = .62 if key else .46 if i % 2 else .38
        with m.at(((R + h / 2 - .03) * math.cos(a), sp + (R + h / 2 - .03) * math.sin(a), 0), roll=math.degrees(a) - 90): m.box((math.pi * R / k * 1.075, h, D + (.16 if key else .08)), tint(CHALK if key else STN, rng, .88, 1.08), STONE, .035, taper=1.0, solid=False)
    m.box((T * 2 + .28, .16, D + .34), STN, STONE, .05, pos=(0, top + .06, 0), solid=False); m.box((T * 2 + .14, .10, D + .18), STN2, STONE, .03, pos=(0, top - .06, 0), solid=False)
    rh = (D / 2 + .34) * .62; hw = T + .22; e = D / 2 + .34; y0 = top + .14
    for s in (1, -1):
        a, b, c, d = (-hw * s, y0, s * e), (hw * s, y0, s * e), (hw * s, y0 + rh, 0), (-hw * s, y0 + rh, 0); m.tiles(a, b, c, d, TERRA2, rng, .30, .42); m.quad(a, b, c, d, '#5a3226', WOOD); m.under(TERRA2); m.quad(*(np.array(x) - (0, .03, 0) for x in (b, a, d, c)), '#5a3226', WOOD, (0, -.85, -.52 * s), solid=False)
        m.tris([[(s * (hw - .08), y0, e - .1), (s * (hw - .08), y0, -e + .1), (s * (hw - .08), y0 + rh - .06, 0)][::s]], [[(s, 0, 0)] * 3], '#c98a72', PLASTER)
    m.barrels((-hw - .04, y0 + rh + .02, 0), (hw + .04, y0 + rh + .02, 0), np.array((0, 0, 1.)), np.array((0, 1., 0)), TERRA2, rng, .15, .38, (-14, 194))
    for z, s in ((D / 2 + .012, 1), (-D / 2 - .012, -1)):                                              # a carved fish on the keystone's shoulders
        with m.at((0, sp + R + .10, z + s * .07), yaw=0 if s > 0 else 180):
            m.grid(lambda u, v: np.stack([(u - .5) * .30, .055 * np.sin(np.clip(u * 1.18, 0, 1) * math.pi) ** .8 * (v * 2 - 1) + .045 * (v * 2 - 1) * np.clip((u - .84) * 6, 0, 1), .028 * np.sin(v * math.pi) * np.sin(np.clip(u * 1.1, 0.02, .98) * math.pi) + .003], -1), 14, 8, STN2, STONE, solid=False)
    with m.at((0, sp + R - .02, 0)):                                                                   # a lantern on a chain
        m.tube([(0, 0, 0), (0, -.55, 0)], .010, IRONB, METAL, 6, solid=False); m.lathe([(0, -.52), (.05, -.56), (.17, -.66), (.17, -.69), (.02, -.69)], IRONB, METAL, 6, solid=False); m.lathe([(.10, -1.02), (.13, -1.05), (.10, -1.08), (0, -1.12)], IRONB, METAL, 6, solid=False)
        for i in range(6): a = i * TAU / 6; m.tube([(.15 * C(a), -.69, .15 * Sn(a)), (.11 * C(a), -1.03, .11 * Sn(a))], .009, IRONB, METAL, 5, solid=False)
