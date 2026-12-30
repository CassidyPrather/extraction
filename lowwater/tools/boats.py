"""Open boats, planked the way they are built: strakes that lap, ribs inside, a keel, a stem and a stern board."""
import math
import numpy as np
from kit import *
import props as pr
from props import WOODC, WOODD, WOODL


def hull(m, L, B, H, color, rng, trim=WOODL):
    """A clinker boat, bow towards +z, its lowest plank at y = 0."""
    if L < 2: return toy(m, L, B, H, color, trim)
    N, LAP, TH = 7, .024, .018
    def lines(s):                                             # half beam, keel and sheer, s from -1 (stern) to 1
        a = np.abs(s); return B / 2 * np.clip(1 - a ** 2.4 * np.where(s > 0, 1, .55), 0, 1) ** .75, .16 * a ** 2 * H, H * (1 + .38 * a ** 2.5 * np.where(s > 0, 1.2, .6))
    def at(s, t, side, o=0.0):                                # t from the keel up to the sheer; o outward
        b, k, h = lines(s); c = lambda t: (b * t ** .75, k + (h - k) * t ** 2.3); x, y = c(t); (x1, y1), (x0, y0) = c(np.minimum(t + .01, 1)), c(np.maximum(t - .01, 0)); d = np.hypot(x1 - x0, y1 - y0) + 1e-9
        return np.stack(np.broadcast_arrays(side * (x + o * (y1 - y0) / d), y - o * (x1 - x0) / d, s * L / 2), -1)
    def width(s, y): b, k, h = lines(s); return b * np.clip((y - k) / (h - k), 0, 1) ** (.75 / 2.3)
    def face(ref, sign=1):                                    # turn the last piece's normals away from ref, a point or a line along the boat
        R, o = m.stack[-1]; q = (m.P[-1] - o) @ R - np.asarray(ref, float) if not callable(ref) else ref((m.P[-1] - o) @ R); m.N[-1] = m.N[-1] * np.sign(((m.N[-1] @ R) * q).sum(-1, keepdims=True) * sign + 1e-9)
    axis = lambda p: (p - (0, H, 0)) * (1, 1, .05)
    t = np.linspace(0, 1, 200); g = at(np.zeros(200), t, 1); g = np.r_[0, np.cumsum(np.linalg.norm(np.diff(g, axis=0), axis=1))]; knots = np.interp(np.linspace(0, g[-1], N + 1), g, t); knots[0] = 0
    along = lambda u: 1 - 2 * (1 - u) ** 1.5      # closer together where the bow turns
    bottom = pr.tint('#7a3d31', rng); two = lambda V: np.broadcast_to(np.where((np.abs(np.linspace(-1, 1, V.shape[1])) < knots[2])[None, :, None], bottom, rgb(color) if isinstance(color, str) else color), V.shape)
    m.grid(lambda u, v: at(u * 2 - 1, np.abs(v * 2 - 1), np.sign(v - .5) + (v == .5)), 20, 14, two, WOOD); pr.drop(m); e_ = at(np.full(15, -1.), np.abs(np.linspace(-1, 1, 15)), np.sign(np.linspace(-1, 1, 15)) + (np.arange(15) == 7)); m.tris(np.stack([np.tile([[0, H, -L / 2]], (14, 1)), e_[:-1], e_[1:]], 1), np.tile((0., 0., -1.), (14, 3, 1)), color, WOOD, solid=False); pr.drop(m); j0 = len(m.P)          # to bump into, and all a puddle shows of the planks
    for side in (-1, 1):
        for i in range(N):
            a, b = knots[i], knots[i + 1]; c = pr.tint(bottom if i < 2 else color, rng, .9, 1.08); w = pr.tint(WOODL, rng, .86, 1.04) * [.30, .42, .62, .82, .96, 1.04, 1.06][i]          # oiled at the top, black with bilge at the bottom
            lit = lambda V, c=c: np.broadcast_to(c, V.shape) * np.interp(np.linspace(0, 1, V.shape[1]), [0, .30, .75, 1], [1.12, 1.0, .92, .50 if i < N - 1 else .92])[None, :, None]          # each one shades the top of the next
            m.grid(lambda u, v: at(along(u), a + (b - a) * v, side, LAP * (1 - v)), 34, 4, lit, WOOD if bare(c) else PAINT, solid=False); face(axis)
            if i:                                             # copper rivets, clenched every span along the lap
                sr = np.arange(-.93, .80, .17 * 2 / L * 1.0) + .02 * (i % 2); lo_ = at(sr, np.full(len(sr), a + (b - a) * .13), side, LAP * .87 + .0012); e1 = at(sr + .0055 * 2 / L, np.full(len(sr), a + (b - a) * .13), side, LAP * .87 + .0012) - lo_; e2 = at(sr, np.full(len(sr), a + (b - a) * .16), side, LAP * .84 + .0012) - lo_; e2 = norm(e2) * .0055; nn_ = norm(np.cross(e1, e2)); nn_ = nn_ * np.sign(nn_[:, :1] * side + 1e-9)
                m.tris(np.concatenate([np.stack([lo_ - e1 - e2, lo_ + e1 - e2, lo_ + e1 + e2], 1), np.stack([lo_ - e1 - e2, lo_ + e1 + e2, lo_ - e1 + e2], 1)]), np.repeat(np.concatenate([nn_, nn_])[:, None], 3, 1), '#5d6b55' if L > 4 else '#b5794a', METAL, 0, False)
            m.grid(lambda u, v: at(along(u), a + (b - a) * v, side, LAP * (1 - v) - TH), 34, 2, w, WOOD, solid=False); face(axis, -1)
            m.grid(lambda u, v: at(-1. + 0 * u, a + (b - a) * v, side, LAP * (1 - v) - (TH + .012) * u), 1, 4, w * .9, WOOD, solid=False); face(lambda p: p * 0 + (0, 0, -1))          # its sawn end, at the stern
            if i:
                m.grid(lambda u, v: at(along(u), a + 0 * v, side, LAP * v), 34, 1, c * .42, WOOD if bare(c) else PAINT, solid=False); face(lambda p: p * 0 + (0, -1, 0))
                m.grid(lambda u, v: at(along(u), a + 0 * v, side, LAP * v - TH), 34, 1, w * .8, WOOD, solid=False); face(lambda p: p * 0 + (0, 1, 0))
    m.unmirrored = getattr(m, 'unmirrored', set()) | set(range(j0, len(m.P)))
    def bar(P, A, Q, x0, x1, y0, y1, c, bev=.006, caps=False):
        """A squared timber along P: x along A, y along Q."""
        prof = np.array([(x0 + bev, y0), (x1 - bev, y0), (x1, y0 + bev), (x1, y1 - bev), (x1 - bev, y1), (x0 + bev, y1), (x0, y1 - bev), (x0, y0 + bev)]); n = len(P); A, Q = (np.broadcast_to(np.asarray(q, float), P.shape) for q in (A, Q)); mid = P + A * (x0 + x1) / 2 + Q * (y0 + y1) / 2
        for p, q in zip(prof, np.roll(prof, -1, 0)):
            def f(u, v): i = np.round(u * (n - 1)).astype(int); r = p + (q - p) * v[..., None]; return P[i] + A[i] * r[..., :1] + Q[i] * r[..., 1:]
            m.grid(f, n - 1, 1, c, WOOD, solid=False); e = (p + q) / 2 - ((x0 + x1) / 2, (y0 + y1) / 2); R = m.stack[-1][0]
            want = A[0] * e[0] + Q[0] * e[1]; d = (A[:-1] * e[0] + Q[:-1] * e[1]); d = np.concatenate([d, d]) @ R.T; m.N[-1] = m.N[-1] * np.sign((m.N[-1] * d[:, None]).sum(-1, keepdims=True) + 1e-9)
    def outward(P, side):                                     # level, square to a line that runs along the side
        d = norm(np.gradient(P, axis=0)); a = np.cross(d, (0, 1, 0)); a = norm(a * np.sign(a[len(a) // 3, 0] * side)); return a, norm(np.cross(a, d) * np.sign(np.cross(a, d)[len(a) // 3, 1]))
    U = along(np.linspace(0, .995, 44))
    for side in (-1, 1):
        P = at(U, np.ones(44), side); A, Q = outward(P, side); bar(P, A, Q, -.050, .034, -.016, .030, trim, .010)                       # gunwale
        P = at(U, np.full(44, knots[N - 1]), side, LAP); A, Q = outward(P, side); bar(P, A, Q, -.004, .020, -.018, .018, trim, .007)          # rubbing strake
        P = at(U[:-2], np.full(42, .775), side, -TH); A, Q = outward(P, side); bar(P, A, Q, -.044, .002, -.022, .022, pr.tint(WOODC, rng), .006)      # what the seats rest on
    P = np.stack([0 * U, lines(U)[1], U * L / 2], -1); d = norm(np.gradient(P, axis=0)); bar(P, (1, 0, 0), norm(np.cross(d, (1, 0, 0))), -.026, .026, -.040, .034, bottom, .008)
    _, k, h = lines(np.array(1.0)); m.box((.072, h - k + .17, .115), trim, WOOD, .014, pos=(0, (h + k) / 2 + .045, L / 2 + .012), solid=False, fine=True)          # the stem
    if L < 5.5:                                               # somewhere to pull an oar against: two pins in a block, a forearm behind the middle seat
        for side in (-1, 1):
            z = L * .06 - .30; p = at(np.array(z * 2 / L), np.array(1.0), side); r = at(np.array(z * 2 / L + .02), np.array(1.0), side) - p
            with m.at(tuple(p + (-side * .008, .044, 0)), yaw=math.degrees(math.atan2(r[0], r[2]))):
                m.box((.046, .034, .30), trim, WOOD, .008, solid=False, fine=True)
                for e in (-.05, .05): m.lathe([(.011, -.02), (.012, .10), (.009, .115), (0, .118)], WOODC, WOOD, 9, solid=False); m.P[-1] = m.P[-1] + m.stack[-1][0] @ np.array([0, 0, e])
    q = np.linspace(-1, 1, 33)
    for z in np.arange(-L / 2 + .06, L / 2 - .32, .345):      # ribs, bent in one piece from gunwale to gunwale
        s = np.full(33, z * 2 / L); P = at(s, np.abs(q) * .985, np.where(q < 0, -1, 1), -TH - .011); o = at(s, np.abs(q) * .985, np.where(q < 0, -1, 1), 1.0) - at(s, np.abs(q) * .985, np.where(q < 0, -1, 1), 0.0); bar(P, norm(o), (0, 0, 1), -.018, .012, -.023, .023, pr.tint(WOODD, rng, .70, .92), .006)
    b, k, h = (float(x) for x in lines(np.array(-1.0))); top = H * 1.02; ys = np.linspace(k, top, 5)
    for y0, y1 in zip(ys, ys[1:]):                            # the stern board, four planks
        for dz, c, sg in ((-.006, pr.tint(color, rng, .9, 1.08), -1), (.034, pr.tint(WOODL, rng, .74, 1.0), 1)):
            def f(u, v): y = y0 + .001 + (y1 - y0 - .002) * v ** (2.3 if y0 == ys[0] else 1); return np.stack([(u * 2 - 1) * (width(np.full(u.shape, -1.0), y) + .004), y, u * 0 - L / 2 + dz], -1)          # out to the planks nailed round it, however sharply they turn under
            m.grid(f, 8, 12 if y0 == ys[0] else 4, c, WOOD, solid=False); face(lambda p: p * 0 + (0, 0, sg))
    m.box((2 * float(width(np.array(-1.0), top)) + .05, .055, .085), trim, WOOD, .012, pos=(0, top + .02, -L / 2 + .012), solid=False, fine=True)
    for z, y in ((-L * .27, .62), (L * .06, .62), (L * .3, .72)):
        s = np.array(2 * z / L); hw = float(width(s, H * y)) - .025; m.box((2 * hw, .05, .28), trim, WOOD, .015, pos=(0, H * y, z)); pr.drop(m)
        for e in (-1, 1): pr.plank(m, (2 * hw, .032, .137), trim, (0, H * y + .008, z + e * .0705), rng, .008, .10, solid=False)
        for side in (-1, 1):                                  # a grown knee holds each end to the side
            x0, y0 = hw + .012, H * y + .024; u_ = np.linspace(0, 1, 9); up = .74 * (H * .96 - y0) + .05
            cv = np.stack([x0 - .20 + .175 * np.sin(u_ * math.pi / 2), y0 + .012 + up * (1 - np.cos(u_ * math.pi / 2))], -1); bk = np.where(u_[:, None] < .5, np.stack([x0 - .20 + .20 * u_ * 2, y0 + 0 * u_], -1), np.stack([width(s, y0 + up * (u_ * 2 - 1).clip(0)) - .018, y0 + up * (u_ * 2 - 1).clip(0) * 1.02], -1)); c = pr.tint(WOODC, rng)
            for sz in (-1, 1):
                m.grid(lambda u, v: (lambda i: np.concatenate([(cv[i] + (bk[i] - cv[i]) * v[..., None]) * (side, 1), np.full(u.shape + (1,), z + sz * .017)], -1))(np.round(u * 8).astype(int)), 8, 1, c, WOOD, solid=False); face(lambda p: p * 0 + (0, 0, sz))
            m.grid(lambda u, v: (lambda i: np.concatenate([cv[i] * (side, 1), (z - .017 + .034 * v)[..., None]], -1))(np.round(u * 8).astype(int)), 8, 1, c, WOOD, solid=False); face((side * (x0 + .1), y0 - .1, z))


def toy(m, L, B, H, color, trim=WOODL):
    """The same lines, plainly: the little ship in the church, its timbers as thin as it is short."""
    k = L * .14
    def sec(u, v, o=0.0):
        s = u * 2 - 1
        beam = (B / 2 - o) * np.power(np.clip(1 - np.abs(s) ** 2.4 * np.where(s > 0, 1, .55), 0, 1), .75)
        th = (v - .5) * 2
        x = beam * np.sign(th) * np.abs(th) ** .75
        keel = .16 * np.abs(s) ** 2 * H; sheer = H * (1 + .38 * np.abs(s) ** 2.5 * np.where(s > 0, 1.2, .6))
        y = keel + o + (sheer - keel - o) * np.abs(th) ** 2.3
        return np.stack([x, y, s * (L / 2 - o)], -1)
    m.grid(lambda u, v: sec(u, v), 20, 14, color, WOOD)
    m.grid(lambda u, v: sec(u, 1 - v, .05 * k), 20, 14, lambda V: rgb(WOODL) * (.80 + .34 * ((np.floor(V[..., 1:2] / .1 / k) * .381) % 1)), WOOD)
    for i, s in ((-2, 1), (-1, -1)):                 # planking faces out, lining faces in
        c = m.point((0, H * .9, 0)); R = m.stack[-1][0]; q = (m.P[i] - c) @ R * (1, 1, .05)
        m.N[i] = m.N[i] * np.sign(((m.N[i] @ R) * q).sum(-1, keepdims=True) + 1e-9) * s
    for v in (0.0, 1.0):
        u = np.linspace(0, 1, 21); p = sec(u, np.full(21, v)); m.tube(p, .05 * k, trim, WOOD, 8, solid=False)
    e = sec(np.zeros(17), np.linspace(0, 1, 17)); e[:, 1] = np.minimum(e[:, 1], H * 1.03); w = [q for q in e if q[1] < H * 1.02]        # the stern board
    for dz, c, s in ((0, color, -1), (.05 * k, WOODL, 1)):
        for a, b in zip(e, e[1:]): m.tris([[a + (0, 0, dz), b + (0, 0, dz), (0, H * 1.03, e[0][2] + dz)]], [[(0, 0, s)] * 3], c, WOOD, solid=False)
    m.box((e[:, 0].max() * 2, .06 * k, .11 * k), trim, WOOD, .015 * k, pos=(0, H * 1.04, e[0][2] + .025 * k), solid=False)
    for (v0) in (.1, .2, .8, .9):
        u = np.linspace(.02, .98, 21); p = sec(u, np.full(21, v0), -.002); m.tube(p, .022 * k, color, WOOD, 5, solid=False)
    for z, y in ((-L * .27, .62), (L * .06, .62), (L * .3, .72)):
        hw = B / 2 * (1 - abs(2 * z / L) ** 2.4) ** .75
        m.box((hw * 1.75, .05 * k, .28 * k), trim, WOOD, .015 * k, pos=(0, H * y, z))
    for i in range(11):
        z = -L * .39 + i * L * .076; s = 2 * z / L; hw = (B / 2 - .06 * k) * (1 - abs(s) ** 2.4 * (1 if s > 0 else .55)) ** .75
        a = np.linspace(-1, 1, 9)
        m.tube([(hw * np.sign(q) * abs(q) ** .75, .06 * k + .1 * s * s * H + (H * .97) * abs(q) ** 2.3, z) for q in a], .025 * k, WOODC, WOOD, 6, solid=False)
