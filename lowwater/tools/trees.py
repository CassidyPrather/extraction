"""The living trees of the home shore. A crown is not one ball on a stick: limbs leave the trunk one above another, each carries a bough of leaves
of its own, flat below and heaped above, and between the boughs you see the sky."""
import math
import numpy as np
from kit import *

BARK = dict(oak='#7a6a55', cherry='#6d5348', birch='#d9d2c2', poplar='#8a8069')


def boughs(form, rng):
    """Where the masses of leaves are, how big, and how high each one's limb leaves the trunk: ((x, y, z), (across, up), from)."""
    B = []; a0 = rng.random() * 6.28
    def ring(n, r, y, w, h, frm, dr=.16, dy=.16):
        nonlocal a0; a0 += 1.1
        for k in range(n): a = a0 + k * 6.2832 / n + rng.normal(0, .22); q = r * (1 + rng.normal(0, dr)); B.append(((math.cos(a) * q, y + rng.normal(0, dy), math.sin(a) * q), (w * rng.uniform(.74, 1.24), h * rng.uniform(.80, 1.22)), frm * rng.uniform(.82, 1.12)))
    if form == 'oak': y = rng.uniform(2.35, 2.85); ring(5, 1.56, y, 1.08, .80, 1.45, dy=.34); ring(4, .92, y + .95, 1.06, .84, 1.95, dy=.30); ring(1, .28, y + 1.76, .98, .80, 2.4); H = y + 1.9
    elif form == 'cherry': y = rng.uniform(2.1, 2.5); ring(4, 1.10, y, .92, .74, 1.2); ring(4, .92, y + .92, .92, .80, 1.6); ring(2, .36, y + 1.78, .84, .80, 2.1); H = y + 2.0
    elif form == 'birch':
        H = rng.uniform(5.0, 5.9); n = 10
        for k in range(n): t = k / (n - 1); a = a0 + k * 2.4 + rng.normal(0, .3); r = (.92 * (1 - t) ** .75 + .06) * rng.uniform(.8, 1.2); w = (.36 + .42 * math.sin(math.pi * min(1, .28 + t * .72))) * rng.uniform(.85, 1.15); B.append(((math.cos(a) * r, 1.75 + t * (H - 1.95), math.sin(a) * r), (w, w * rng.uniform(1.05, 1.35)), 1.35 + t * (H - 2.0)))
    else:
        H = rng.uniform(6.6, 7.8); n = 13
        for k in range(n): t = k / (n - 1); a = a0 + k * 2.4 + rng.normal(0, .3); w = (.30 + .46 * math.sin(math.pi * min(1, .20 + t * .80)) ** .8) * rng.uniform(.88, 1.12); r = w * .55 * (1 - t * .8); B.append(((math.cos(a) * r, 1.05 + t * (H - 1.75), math.sin(a) * r), (w, w * rng.uniform(1.45, 1.8)), .7 + t * (H - 2.2)))
    return B, H


def leaf_tree(m, x, y, z, s, seed, cols, tall=False, detail=1, form='oak', slope=None, touch=True):
    """detail: 0 never nearer than forty metres, 1, 2, and 3 for those by the house, leaf by leaf. slope(x, z): how far the ground lies above y there. touch: you can come near enough to see one leaf from the next."""
    rng = np.random.default_rng(seed + 4000); form = 'poplar' if tall else form; B, H = boughs(form, rng)
    under = lambda c, w: c[1] - w[1] * .72                     # how low a bough hangs. Whoever walks under a tree keeps their head out of it: a big one's boughs hang higher, and a small one you can't walk under
    if detail and s > 1.1 and form in ('oak', 'cherry'): up = [max(0, 2.05 / s - under(c, w)) for c, w, _ in B]; B = [((c[0], c[1] + u, c[2]), w, frm + u * .5) for (c, w, frm), u in zip(B, up)]; H += max(up) * .4
    base = rgb(cols[int(rng.integers(len(cols)))]) * rng.uniform(.88, 1.12); nu, nv = ((9, 6), (12, 7), (16, 10), (20, 13))[detail]; yaw = rng.random() * 360
    bc = np.array([b[0] for b in B]); bw = np.array([b[1] for b in B]); lean = rng.normal(0, .10, 2)
    with m.at((x, y, z), yaw=yaw, scale=s):
        # the trunk: swelling into the roots that hold it, and going on up into the crown
        thick = dict(oak=.26, cherry=.21, birch=.125, poplar=.21)[form]; top = H - .5; k_ = 7 if form in ('birch', 'poplar') else 6; wob = rng.normal(0, 1, (2, 3)); n_ = int(rng.integers(5, 8)); ph = rng.random() * 6.28
        axis = lambda h: np.stack([lean[0] * h * .5 + .07 * np.sin(h * 1.1 + wob[0, 0]) * np.minimum(h, 1), h, lean[1] * h * .5 + .07 * np.sin(h * 1.3 + wob[1, 0]) * np.minimum(h, 1)], -1)
        hs = np.array([-.55, -.12, 0, .10, .26, .55, 1.0, 1.6, 2.4, top]) if detail else np.array([-.4, -.1, .15, .5, 1.6, top]); hs = hs[(hs <= top)]
        if slope is not None: g = math.radians(yaw); ground = lambda X, Z: slope(x + s * (X * math.cos(g) + Z * math.sin(g)), z + s * (Z * math.cos(g) - X * math.sin(g))) / s
        else: ground = lambda X, Z: X * 0
        def bole(u, v):
            h = np.interp(v, np.linspace(0, 1, len(hs)), hs); a = (1 - u) * 6.28318; r = thick * (1 - .80 * np.clip(h / top, 0, 1) ** .9); low = np.exp(-np.maximum(h, -.12) / .20); r = r * (1 + low * (.42 + .62 * np.cos(a * n_ + ph + .8 * np.sin(a + ph)))) * (1 + .10 * np.sin(a * 3 + h * 1.4 + ph)); o = axis(h); X, Z = o[..., 0] + np.cos(a) * r, o[..., 2] + np.sin(a) * r
            return np.stack([X, h + ground(X, Z) * np.exp(-np.maximum(h, 0) / .35), Z], -1)
        def bark(V):
            c = rgb(BARK[form]) * (.80 + .36 * noise(V * (5, 1.6, 5) + seed))[..., None]; foot = np.exp(-np.maximum(V[..., 1], 0) / .45)[..., None]
            if form == 'birch': c = c * np.where(noise(V * (2.2, 11, 2.2) + seed) > .70, .30, 1)[..., None]
            return c * (1 - .42 * foot) + rgb('#5f6638') * .22 * foot * (noise(V * 6 + seed) > .5)[..., None]
        m.grid(bole, (5, 9, 13, 18)[detail], len(hs) - 1, bark, DEAD, solid=bool(detail))
        U, H_ = np.meshgrid(np.linspace(0, 1, (5, 9, 13, 18)[detail] + 1), hs, indexing='ij'); q = lambda A: [A[:-1, :-1], A[1:, :-1], A[1:, 1:], A[:-1, 1:]]; q_ = lambda A: (lambda a: np.concatenate([np.stack([a[0], a[1], a[2]], 1), np.stack([a[0], a[2], a[3]], 1)]))([x.reshape(-1) for x in q(A)])
        m.S[-1] = q_(H_) * s + rng.integers(0, 40); m.G[-1] = np.clip(q_(U - .5) * 6.28318 * thick * 1.15 * s, -4.5, 4.5) * .1          # bark runs up a tree, however wide its roots
        m.tags.append(('shades', len(m.P) - 1, len(m.P)))
        low = [math.hypot(c[0], c[2]) + w[0] * .72 for c, w, _ in B if under(c, w) * s < 1.9]
        if detail and low:
            r = min(max(low), 1.5 / s); q = [np.array([math.cos(i * math.pi / 4) * r, 0, math.sin(i * math.pi / 4) * r]) for i in range(9)]; at = lambda c, h: m.point(c + (0, h, 0))
            m.col.append(np.array([t for a, b in zip(q, q[1:]) for t in ((at(a, -.5), at(a, 1.9 / s), at(b, 1.9 / s)), (at(a, -.5), at(b, 1.9 / s), at(b, -.5)))]))
        # a limb to every bough, up and out, bending as it goes
        for (c, w, frm) in B:
            if (detail == 0 and w[0] < .9) or form == 'poplar' and detail < 2: continue
            c = np.array(c); a = axis(np.array(min(frm, top - .25))); d = c - a; L = np.linalg.norm(d); r = thick * (.46 if form in ('oak', 'cherry') else .30) * (1 - .45 * frm / top); mid = a + d * .45 + (0, -.16 * L, 0) + rng.normal(0, .05, 3) * L; q = np.linspace(0, 1, 5 if detail > 1 else 4)[:, None]; P = a * (1 - q) ** 2 + mid * 2 * q * (1 - q) + (c - (0, w[1] * .1, 0)) * q ** 2
            m.tube(P, np.linspace(r, r * .35, len(P)), rgb(BARK[form]) * (.72 if form != 'birch' else .55), DEAD, (4, 5, 6, 7)[detail], solid=False)
            if detail > 1 and form != 'poplar':              # and it forks
                for _ in range(2): e = c + rng.normal(0, 1, 3) * (w[0] * .42, w[1] * .16, w[0] * .42); i = int(rng.integers(1, len(P) - 1)); m.tube([P[i], (P[i] + e) / 2 + (0, -.05, 0), e], [r * .5, r * .34, r * .16], rgb(BARK[form]) * .62, DEAD, 5, solid=False)
        # the boughs
        off = rng.uniform(0, 90, (len(B), 3)); tone = rng.uniform(.88, 1.12, len(B)); tone *= np.interp(bc[:, 1], [bc[:, 1].min(), bc[:, 1].max()], [.86, 1.10]); warm = np.where(rng.random(len(B)) < .3, 1, 0)[:, None] * np.array([.10, .01, -.05]) + 1
        def swell(k, d):                                      # how far bough k reaches towards d, for points d on the unit ball
            p = d * 1.7 + off[k]; n = np.clip(1 - np.abs(noise(p * 1.25) * 2 - 1) * 1.5, 0, 1); f = 1 - np.abs(noise(p * 2.7 + 31) * 2 - 1); n = n * .6 + f * .4; r = .66 + .52 * n; v = d * np.stack([bw[k][..., 0], bw[k][..., 1] * np.where(d[..., 1] < 0, .62, 1), bw[k][..., 0]], -1); o_ = bc[k][..., [0, 2]] / np.maximum(np.linalg.norm(bc[k][..., [0, 2]], axis=-1, keepdims=True), .5); v[..., 1] -= .26 * (v[..., 0] * o_[..., 0] + v[..., 2] * o_[..., 1]); return bc[k] + v * r[..., None], n          # it hangs lower at its outer end
        def shade(k, d, n, V): up = np.clip(d[..., 1] * .5 + .5, 0, 1); return base * tone[k][..., None] * warm[k] * ((.46 + .58 * up ** .8) * (.70 + .42 * n) * (.90 + .20 * noise(V * 1.9 + seed)))[..., None]
        j = len(m.P)
        for k in range(len(B)):
            K = np.full((nu + 1, nv + 1), k); g = {}
            def skin(u, v): a, e = (1 - u) * 6.28318, (v - .5) * math.pi; d = np.stack([np.cos(a) * np.cos(e), np.sin(e), np.sin(a) * np.cos(e)], -1); P, n = swell(K, d); g.update(d=d, n=n); return P
            m.grid(skin, nu, nv, lambda V: shade(K, g['d'], g['n'], V), WEED, solid=False)
            q = (m.P[-1] - m.stack[-1][1]) @ m.stack[-1][0] / s ** 2; q = (q[:, :, None] - bc) / np.stack([bw[:, 0], bw[:, 1] * .62, bw[:, 0]], -1); seen = ~((np.linalg.norm(q, axis=3) < .64) & (np.arange(len(B)) != k)).all(1).any(1)          # what lies deep in another bough nobody sees
            for l in 'PNCKSG': getattr(m, l)[-1] = getattr(m, l)[-1][seen]
            m.G[-1] = m.G[-1] + .3                            # the shader paints it in dabs
        m.tags.extend(('shades', i, i + 1) for i in range(j, len(m.P)))
        # leaves, standing off the boughs, and at their edges out past them
        n = (300, 1500, 3800, 6200)[detail]; big = (.130, .098, .082, .072)[detail] * (.82 if form == 'birch' else 1)
        k = rng.choice(len(B), n * 2, p=bw[:, 0] ** 2 / (bw[:, 0] ** 2).sum()); a = rng.random(n * 2) * 6.28318; e = rng.uniform(-.55, 1, n * 2); d = np.stack([np.cos(a) * np.sqrt(1 - e * e), e, np.sin(a) * np.sqrt(1 - e * e)], -1); c, f = swell(k, d)
        q = (c[:, None] - bc) / np.stack([bw[:, 0], bw[:, 1], bw[:, 0]], -1); hid = (np.linalg.norm(q, axis=2) + 9 * (np.arange(len(B)) == k[:, None])).min(1) < .80; i = np.flatnonzero(~hid)[:n]; k, d, c, f = k[i], d[i], c[i], f[i]; n = len(i)          # none inside another bough
        out = norm(d * np.stack([1 / bw[k, 0], 1 / bw[k, 1], 1 / bw[k, 0]], -1)); spray = rng.random(n) < (.5, .17, .12, .08)[detail]; L = big * (rng.uniform(.70, 1.35, n) * np.where(spray, 2.1, 1))[:, None];          # a few are whole sprays: thin.py keeps the big ones longest, so the edge of a crown stays ragged from across the bay
        side = norm(np.cross(out, rng.normal(0, 1, (n, 3)))); fly = (rng.random(n) < .48) | spray & (rng.random(n) < .7)          # some stand straight out
        t = norm(side + out * np.where(fly, 1.5, rng.uniform(-.1, .75, n))[:, None] + (0, -.35, 0)); face = norm(np.cross(t, np.cross(out + rng.normal(0, .35, (n, 3)), t))); b = np.cross(face, t); o = c + out * np.where(fly, rng.uniform(-.04, .17, n), rng.uniform(-.06, .05, n))[:, None]          # the edge is loose, so you never see the bough's own outline
        pt = lambda u, v, w: o + b * L * u + t * L * v + face * L * w
        S = [pt(0, -1, 0), pt(.50, -.05, .16), pt(0, 1.25, -.12), pt(-.50, -.05, .16)]; T = np.stack([np.stack([S[0], S[1], S[2]], 1), np.stack([S[0], S[2], S[3]], 1)], 1)
        C = shade(k, d, f, c) * (rng.uniform(.86, 1.20, n) * np.where(rng.random(n) < .06, 1.35, 1))[:, None]; C0 = C; w = T.shape[1]; tip = np.array([.80, 1.0, 1.12])
        N = norm(out * .75 + face * .45); T1, N1, C1 = T.reshape(-1, 3, 3), np.repeat(np.repeat(N, w, 0)[:, None], 3, 1), np.repeat(C, w, 0)[:, None] * tip[None, :, None]
        Tb = T[fly].reshape(-1, 3, 3)[:, ::-1]; Nb = np.repeat(np.repeat(norm(out * .45 - face * .60)[fly], w, 0)[:, None], 3, 1); Cb = np.repeat(C[fly] * .85, w, 0)[:, None] * tip[None, ::-1, None]
        g = np.cross(T1[:, 1] - T1[:, 0], T1[:, 2] - T1[:, 0]); bad = (g * N1[:, 0]).sum(1) < 0; T1[bad] = T1[bad][:, ::-1]
        def hang(T, N, C, flag=0): m.tris(T, N, base, WEED, solid=False); m.C[-1] = C; m.G[-1] = m.G[-1] + flag; m.sheer = getattr(m, 'sheer', set()) | {len(m.P) - 1}          # the skins behind stop the light
        A = np.concatenate([T1, Tb]), np.concatenate([N1, Nb]), np.concatenate([C1, Cb]); one = np.r_[np.repeat(spray, w), np.repeat(spray[fly], w)]
        if not detail or not touch or not spray.any(): hang(*A); return
        hang(*(q[~one] for q in A)); hang(*(q[one] for q in A), .10)                          # a spray is a single blade, which will do from twenty metres; nearer than that thin.py puts its leaves in the place of it
        i = np.flatnonzero(spray); T, N, C = [], [], []
        many = 6 if detail > 1 else 5
        for v in range(many):
            sg = (0 if v == many - 1 else 1 if v % 2 else -1) + rng.normal(0, .12, (len(i), 1)); l = L[i] * (.50 - .025 * v) * rng.uniform(.8, 1.2, (len(i), 1)); up = norm(face[i] + rng.normal(0, .28, (len(i), 3))); x = norm(t[i] * .72 + b[i] * sg * .85 + (0, -.12, 0)); y = norm(np.cross(up, x)); r = o[i] + t[i] * L[i] * (-.95 + 1.70 / (many - 1) * v) + face[i] * L[i] * .05
            q = lambda u, k, h: r + y * l * u + x * l * k + up * l * h
            K = [q(0, 0, 0), q(.40, .85, .13), q(0, 2.05, -.16), q(-.40, .85, .13)]; F = np.stack([np.stack([K[0], K[1], K[2]], 1), np.stack([K[0], K[2], K[3]], 1)], 1).reshape(-1, 3, 3); c_ = np.repeat(C0[i] * rng.uniform(.82, 1.22, (len(i), 1)), 2, 0)[:, None] * tip[None, :, None]
            for sd in (1, -1): n_ = np.repeat(norm(out[i] * .40 + up * .75 * sd), 2, 0); T.append(F if sd > 0 else F[:, ::-1]); N.append(np.repeat(n_[:, None], 3, 1)); C.append(c_ if sd > 0 else c_[:, ::-1] * .85)
        hang(np.concatenate(T), np.concatenate(N), np.concatenate(C), .05)
