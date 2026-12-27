"""What is inside the church, and the gate at the head of the great stair."""
import math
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
        for z in (-.42, .42): m.tube([(0, 1.08, 0), (0, .34, z)], .004, '#8a7a5c', CLOTH, 5, solid=False)
        hull(m, 1.15, .40, .24, '#a8433a', rng)
        m.box((.012, .10, .74), '#3a3029', WOOD, .003, pos=(0, .00, 0), solid=False)
        m.lathe([(.016, .05), (.010, .98), (0, 1.0)], WOODL, WOOD, 8, solid=False); m.tube([(0, .30, .56), (0, .42, .86)], .008, WOODL, WOOD, 6, solid=False)
        for y, w in ((.40, .50), (.84, .36)): m.tube([(-w / 2, y, .02), (w / 2, y, .02)], .007, WOODL, WOOD, 6, solid=False)
        m.grid(lambda u, v: np.stack([(u - .5) * (.48 - .13 * v), .41 + .42 * v, .03 + .075 * np.sin(v * math.pi) * (1 - .5 * (2 * u - 1) ** 2)], -1), 8, 7, '#e3d8bd', CLOTH, True, solid=False)
        m.grid(lambda u, v: np.stack([.004 * np.sin(v * 9), .32 + (.62 * (1 - u)) * v + .10 * u, .05 + .78 * u + .001 * v], -1), 7, 5, '#e3d8bd', CLOTH, True, solid=False)
        for s in (-1, 1):
            for z in (-.14, .02, .16): m.tube([(s * .19, .24, z), (0, .92, 0)], .0025, '#5c4a34', CLOTH, 4, solid=False)
        m.tris([[(0, .98, 0), (0, .91, 0), (0, .94, -.16)], [(0, .91, 0), (0, .98, 0), (0, .94, -.16)]], [[(1, 0, 0)] * 3, [(-1, 0, 0)] * 3], '#3f6f8f', CLOTH, solid=False)


def reredos(m, rng):
    """Painted boards behind the altar: a net, a boat, and more stars than fish. Faces +z."""
    W, H = 3.9, 2.9
    for i, (x, w, h) in enumerate(((-1.36, 1.10, 2.15), (0, 1.46, 2.75), (1.36, 1.10, 2.15))):
        n = 5
        for u, v in zip((q := np.linspace(-w / 2 + .01, w / 2 - .01, 13)), q[1:]): m.quad(*(((x + e_, .92, .034), (x + f_, .92, .034), (x + f_, h - .39 + math.sqrt(max((w / 2) ** 2 - f_ * f_, 0)) * .75, .034), (x + e_, h - .39 + math.sqrt(max((w / 2) ** 2 - e_ * e_, 0)) * .75, .034)) for e_, f_ in ((u, v),)).__next__(), '#1c1a18', WOOD, (0, 0, 1), solid=False)          # behind the gaps
        for k in range(n):
            bw = w / n; bx = x - w / 2 + (k + .5) * bw; a = lambda q: h - .38 + math.sqrt(max((w / 2) ** 2 - (q - x) ** 2, 0)) * .76
            q = bx - bw / 2 + .003, bx + bw / 2 - .003; mids = np.linspace(q[0], q[1], 4); col = tint(['#356078', '#2b4d66', '#356078'][i], rng, .86, 1.1)
            for u, v in zip(mids, mids[1:]): m.quad((u, .9, .04), (v, .9, .04), (v, a(v), .04), (u, a(u), .04), col, PAINT, (0, 0, 1), solid=False)
        ar = [(x + w / 2 * math.cos(t), h - .38 + w / 2 * .76 * math.sin(t), .055) for t in np.linspace(0, math.pi, 15)]
        m.tube([(x + w / 2, .9, .055)] + ar + [(x - w / 2, .9, .055)], .034, GOLD, WOOD, 7, solid=False)
        m.box((w + .06, .07, .10), GOLD, WOOD, .012, pos=(x, .90, .05), solid=False)
        for s in (-1, 1):                                                       # small turned shafts with ball tops
            with m.at((x + s * (w / 2 + .03), .9, .07)): m.lathe([(.045, 0), (.045, .06), (.028, .10), (.032, (h - .4) * .55), (.026, h - 1.36), (.05, h - 1.30), (.05, h - 1.25), (.02, h - 1.22), (.045, h - 1.17), (0, h - 1.12)], WOODC, WOOD, 10, solid=False)
    def star(x, y, r, c=GOLD):
        a = np.arange(10) * TAU / 10 + math.pi / 2; R = np.where(np.arange(10) % 2 == 0, r, r * .42); p = np.stack([x + R * np.cos(a), y + R * np.sin(a), np.full(10, .046)], 1)
        m.tris([[(x, y, .050), p[k], p[(k + 1) % 10]] for k in range(10)], [[(0, 0, 1)] * 3] * 10, c, PLAIN, solid=False)
    for _ in range(46):
        i = int(rng.integers(0, 3)); x, w, h = ((-1.36, 1.0, 1.85), (0, 1.3, 2.55), (1.36, 1.0, 1.85))[i]; star(x + rng.uniform(-.45, .45) * w, rng.uniform(1.72, h), rng.uniform(.014, .034))
    star(0, 2.42, .13)
    for x, w in ((-1.36, 1.04), (0, 1.40), (1.36, 1.04)):                       # water, in three combed bands
        for k, c in enumerate(('#6fa0a8', '#4f8594', '#8fb8b4')):
            u = np.linspace(-w / 2, w / 2, 25); y = 1.42 - k * .15 + .028 * np.sin(u * 15 + k * 2 + x)
            m.tube(np.stack([x + u, y, np.full(25, .044)], 1), .013, c, PLAIN, 5, solid=False, flat=.5)
        for k in range(3):                                                      # fish
            fx, fy, s = x + rng.uniform(-.32, .32), 1.27 - k * .115, rng.choice([-1, 1]); t = np.linspace(0, TAU, 13)[:-1]; e = [(fx + .075 * math.cos(q), fy + .024 * math.sin(q), .049) for q in t]
            m.tris([[(fx, fy, .049), e[a], e[(a + 1) % 12]] for a in range(12)], [[(0, 0, 1)] * 3] * 12, '#d8c890', PLAIN, solid=False)
            T = [(fx - s * .066, fy, .049), (fx - s * .12, fy + .032, .049), (fx - s * .12, fy - .032, .049)]; m.tris([T if s > 0 else T[::-1]], [[(0, 0, 1)] * 3], '#d8c890', PLAIN, solid=False)
    hullp = [(-.46, 1.62), (-.34, 1.44), (.30, 1.44), (.48, 1.66)]; m.tris([[(hullp[0][0], hullp[0][1], .052), (hullp[a][0], hullp[a][1], .052), (hullp[a + 1][0], hullp[a + 1][1], .052)] for a in (1, 2)], [[(0, 0, 1)] * 3] * 2, '#a8433a', PLAIN, solid=False)
    m.box((.022, .72, .008), '#6b4a30', PLAIN, 0, pos=(0, 1.94, .05), solid=False)
    m.tris([[(.03, 1.70, .052), (.36, 1.72, .052), (.03, 2.24, .052)], [(-.03, 1.70, .052), (-.03, 2.16, .052), (-.28, 1.72, .052)]], [[(0, 0, 1)] * 3] * 2, '#e8dfca', PLAIN, solid=False)


def pulpit(m, rng):
    """Six panelled sides on a stem, with five steps up the back."""
    m.lathe([(.36, 0), (.36, .10), (.20, .18), (.13, .34), (.13, .78), (.24, .94), (.50, 1.06), (.50, 1.10), (0, 1.10)], WOODC, WOOD, 12, solid=False)
    r = .62
    for i in range(6):
        if i == 3: continue
        with m.at((0, 1.10, 0), yaw=i * 60 + 90):
            with m.at((0, 0, r * .866)): pr.panel(m, r - .03, .92, WOODL, (0, .48, 0), rng, frame=.075, th=.035); m.box((r + .06, .06, .13), WOODC, WOOD, .015, pos=(0, .98, .01), solid=False, fine=True); m.box((r + .05, .07, .10), WOODC, WOOD, .015, pos=(0, .02, .01), solid=False, fine=True); m.quad((r / 2, .04, -.02), (-r / 2, .04, -.02), (-r / 2, .95, -.02), (r / 2, .95, -.02), WOODD, WOOD, (0, 0, -1), solid=False)
        a = math.radians(i * 60 + 120)
        with m.at((r * math.sin(a), 1.10, r * math.cos(a))): m.lathe([(.05, -.03), (.05, .05), (.032, .10), (.036, .5), (.030, .86), (.05, .92), (.05, 1.02), (0, 1.03)], WOODC, WOOD, 9, solid=False)
    m.lathe([(0, 1.115), (.60, 1.115)], WOODC, WOOD, 6, solid=False); m.box((1.1, 1.0, 1.1), WOODC, WOOD, pos=(0, 1.55, 0)); pr.drop(m); m.lathe([(.4, 0), (.4, 1.1), (0, 1.1)], WOODC, WOOD, 8); pr.drop(m)
    for k in range(5): m.box((.28, .05, .62), WOODL, WOOD, .012, pos=(-.74 - (4 - k) * .185, .161 + k * .186, 0), fine=True)
    for s in (-1, 1): pr.beam(m, (-1.72, 0, s * .28), (-.52, 1.24, s * .28), .05, .16, WOODC, rng); m.tube([(-1.62, 1.02, s * .31), (-.60, 2.02, s * .31)], .022, WOODC, WOOD, 7, solid=False); [m.tube([(-1.62 + q * 1.02, .14 + q * 1.04, s * .31), (-1.62 + q * 1.02, 1.02 + q, s * .31)], .012, IRONB, METAL, 6, solid=False) for q in (0, .33, .67)]


def fallen(m, rng, r=1.9):
    """Where a piece of roof came down: tiles, a snapped rafter, laths."""
    for i in range(74):
        a, d = rng.uniform(0, TAU), r * abs(rng.normal(0, .42)); y = max(.0, .20 - d * .16) * rng.random(); whole = rng.random() < .45; l = .38 if whole else rng.uniform(.12, .26)
        with m.at((d * C(a), y + .055, d * Sn(a) * .8), yaw=rng.uniform(0, 360), pitch=rng.normal(90, 13), roll=rng.normal(0, 16) + (180 if rng.random() < .3 else 0)):
            j = len(m.P); m.lathe([(.085, 0), (.098, l), (.086, l), (.073, 0), (.085, 0)], tint(TERRA2, rng, .62, 1.12), WOOD if False else STONE, 7, arc=165, solid=False)
    pr.beam(m, (-1.5, .075, -.7), (.75, .253, .55), .15, .17, WOODD, rng); pr.beam(m, (.2, .08, 1.0), (1.55, .10, -.55), .13, .15, WOODD, rng)
    for i in range(7): a = rng.uniform(0, TAU); q = np.array([rng.normal(0, .8), .012, rng.normal(0, .6)]); pr.beam(m, q - (.5 * C(a), 0, .5 * Sn(a)), q + (.5 * C(a), rng.uniform(.0, .20) * (rng.random() < .6), .5 * Sn(a)), .035, .018, WOODL, rng)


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
          '9': '.44,.70 .30,.52 .08,.58 .03,.80 .18,1 .38,.94 .44,.70 .40,.0', '6': '.38,1 .12,.70 .03,.34 .12,.04 .34,.02 .45,.24 .36,.46 .10,.42', '7': '0,.98 .46,1 .16,0', "'": '.06,1 .03,.80', '!': '.10,1 .08,.34|.075,.06 .08,0'}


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
        m.box((.20, .20, .11) if bz > 1 else (.11, .20, .20), I, METAL, .010, pos=(bx + n[0] * .045, foot, bz + n[2] * .045), solid=False, fine=True)          # behind the hands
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
            m.quad((n, 0, -.002), (n + .10, 0, -.002), (n + .10, 6.6, -.002), (n, 6.6, -.002), CHALK, PLASTER, (0, 0, 1), solid=False)
            for c, a, b in band: m.quad((lo, a, 0), (hi, a, 0), (hi, b, 0), (lo, b, 0), c, PLASTER, (0, 0, 1), solid=False)
            m.box((hi - lo, .16, .07), STN2, STONE, .02, pos=((lo + hi) / 2, .10, .02), solid=False)
            for x in wins:                                                                              # stone round each window, inside too
                x = x - T
                m.box((1.55, .10, .16), STN, STONE, .025, pos=(x, 1.65, .05), solid=False)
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
    with m.at((-L / 2 + 3.6, .04, -3.0), yaw=12): pulpit(m, rng)
    with m.at((0, H + .02, 0)): vessel(m, rng, hull)
    with m.at((.0, .04, 1.9), yaw=62): fallen(m, rng, 1.6)
    with m.at((-L / 2 + 4.7, 2.35, -D / 2 + .53)):                                                       # the numbers of the last hymns
        m.box((.52, .92, .035), '#33291f', WOOD, .008, solid=False, fine=True); pr.frame(m, .56, .96, WOODC, .05, .045); m.box((.62, .08, .06), WOODC, WOOD, .015, pos=(0, .53, .01), solid=False)
        for k, t in enumerate(('217', '40', '88')):
            for j, ch in enumerate(t):
                with m.at(((j - (len(t) - 1) / 2) * .118 + rng.normal(0, .0015), .26 - k * .27, .023), roll=rng.normal(0, 1.1)): m.box((.106, .172, .004), tint('#e6dcc0', rng, .84, 1.05), PLAIN, .001, solid=False, fine=True); numeral(m, ch, .118, .0028)
            for y, d in ((-.094, .020), (.092, .014)): m.box((.44, d, .016), WOODC, WOOD, .003, pos=(0, .26 - k * .27 + y, .026), solid=False, fine=True)          # the cards stand in a rail
    for k, (x, c, e) in enumerate(((-3.2 + L / 2 - 2.0, '#3f6f8f', 0), )):                                # the guild's banner
        with m.at((x - L / 2 + 2.0, 3.75, D / 2 - .56), yaw=180):
            m.tube([(-.55, .02, .06), (.55, .02, .06)], .018, WOODC, WOOD, 7, solid=False); [m.tube([(q * .40, .06, -.07), (q * .40, .05, .02), (q * .40, -.004, .06), (q * .40, .015, .088)], .009, IRONB, METAL, 6, solid=False) for q in (-1, 1)]; [m.ball(.032, GOLD, METAL, pos=(q * .56, .02, .06), seg=8, rings=5, solid=False) for q in (-1, 1)]
            banner(m, c)


def gate(m, W, D, rng, tiles=True):
    """A gate over the head of the stairs. x = 0 is the middle of the way through, W wide; z = 0 the middle of its thickness."""
    P, R, sp = 1.05, W / 2, 2.65; T = W / 2 + P; top = sp + R + .95
    for s in (-1, 1):
        x = s * (W / 2 + P / 2)
        m.box((P, top, D), '#c98a72', PLASTER, .02, pos=(x, top / 2, 0))
        m.box((P + .14, .62, D + .14), STN2, STONE, .05, pos=(x, .31, 0), solid=False)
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
        a, b, c, d = (-hw * s, y0, s * e), (hw * s, y0, s * e), (hw * s, y0 + rh, 0), (-hw * s, y0 + rh, 0); m.tiles(a, b, c, d, TERRA2, rng, .30, .42); m.quad(a, b, c, d, '#5a3226', WOOD); m.quad(*(np.array(x) - (0, .03, 0) for x in (b, a, d, c)), '#5a3226', WOOD, (0, -.85, -.52 * s), solid=False)
        m.tris([[(s * (hw - .08), y0, e - .1), (s * (hw - .08), y0, -e + .1), (s * (hw - .08), y0 + rh - .06, 0)][::s]], [[(s, 0, 0)] * 3], '#c98a72', PLASTER)
    m.barrels((-hw - .04, y0 + rh + .02, 0), (hw + .04, y0 + rh + .02, 0), np.array((0, 0, 1.)), np.array((0, 1., 0)), TERRA2, rng, .15, .38, (-14, 194))
    for z, s in ((D / 2 + .012, 1), (-D / 2 - .012, -1)):                                              # a carved fish on the keystone's shoulders
        with m.at((0, sp + R + .10, z + s * .07), yaw=0 if s > 0 else 180):
            m.grid(lambda u, v: np.stack([(u - .5) * .30, .055 * np.sin(np.clip(u * 1.18, 0, 1) * math.pi) ** .8 * (v * 2 - 1) + .045 * (v * 2 - 1) * np.clip((u - .84) * 6, 0, 1), .028 * np.sin(v * math.pi) * np.sin(np.clip(u * 1.1, 0.02, .98) * math.pi) + .003], -1), 14, 8, STN2, STONE, solid=False)
    with m.at((0, sp + R - .02, 0)):                                                                   # a lantern on a chain
        m.tube([(0, 0, 0), (0, -.55, 0)], .010, IRONB, METAL, 6, solid=False); m.lathe([(0, -.52), (.05, -.56), (.17, -.66), (.17, -.69), (.02, -.69)], IRONB, METAL, 6, solid=False); m.lathe([(.10, -1.02), (.13, -1.05), (.10, -1.08), (0, -1.12)], IRONB, METAL, 6, solid=False)
        for i in range(6): a = i * TAU / 6; m.tube([(.15 * C(a), -.69, .15 * Sn(a)), (.11 * C(a), -1.03, .11 * Sn(a))], .009, IRONB, METAL, 5, solid=False)
