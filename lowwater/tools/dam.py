"""The dam, and the cottages on the far shore. Nobody ever stands nearer than two
hundred metres, so nothing here is finer than a hand, but it is all there: a
battered wall in bays, a walkway on small arches, three valve houses whose
gates run in rails down the face, and a board to read the depth from."""
import math
import numpy as np
from kit import *
import props as pr

WALL, PIER, TRIM = '#b3a892', '#a69c88', '#cfc6b0'
BAYS, TOP, FOOT, LEAN = 25, 6.0, -42.0, .24
HOUSES = {8: 0, 12: 1, 16: 0}                          # bay -> is it the tall one
at_t = lambda t: np.array([315.6 - 46 * math.cos(math.radians(t)), 0, 58 + t * 3.9])          # bowed into the lake, which presses it shut
LIFT = {8: 13.4, 12: 0, 16: 11.6}                       # the bed is higher towards the sides, and so are the gates


def aged(m, seed):
    """What a hundred years of a lake going up and down leave on the last thing built: dark to where it mostly stood, pale above that, and streaks under every ledge."""
    P = np.asarray(m.P[-1]); w = np.array([m.point(q) for q in P.reshape(-1, 3)]); a = w[:, 2]; y = w[:, 1]
    n = lambda f, g, k: fbm(np.stack([a * f, y * g, a * 0 + seed * 7.1 + k], 1), 3) - .5
    line = 1.2 + 2.2 * n(.05, 0, 1); wet = np.clip((line - y) / .9 + .5, 0, 1); streak = np.clip(n(.55, .02, 2) * 5, 0, 1); k = (1 - .40 * wet) * (1 - .34 * streak * np.clip((y + 14) / 14, .25, 1)); pale = np.exp(-((y - line - 1.0) / .7) ** 2)
    m.C[-1] = np.asarray(m.C[-1]) * (k * (1 + .22 * pale)).reshape(-1, 3, 1) * (1 - wet.reshape(-1, 3, 1) * np.array([.02, -.03, .06]))


def lamps_lit(m, w, h, color='#5e4526'): m.quad((-w / 2, 0, 0), (w / 2, 0, 0), (w / 2, h, 0), (-w / 2, h, 0), color, GLOW, (0, 0, 1), solid=False)


def battered(m, w0, w1, y0, y1, out, color, kind, nx, ny, spread=0.0):
    """A pier against the leaning face: w0 wide at the bottom, w1 at the top, standing `out` proud of the wall."""
    z = lambda y: (TOP - y) * LEAN
    w = lambda y: w0 + (w1 - w0) * (y - y0) / (y1 - y0)
    deep = lambda y: out * (1 + spread * np.clip((y1 - y) / (y1 - y0), 0, 1))          # they stand further out the lower they go
    m.grid(lambda u, v: (lambda y: np.stack([(u - .5) * w(y), y, z(y) + deep(y)], -1))(y0 + v * (y1 - y0)), nx * 3, ny * 2, color, kind, solid=False); aged(m, 2)
    for s in (-1, 1): m.grid(lambda u, v: (lambda y: np.stack([s * w(y) / 2 + 0 * u, y, z(y) + deep(y) * (1 - u if s > 0 else u)], -1))(y0 + v * (y1 - y0)), 1, ny * 2, color, kind, solid=False); aged(m, 2)


def sash(m, w, h, arch, color=CHALK):
    """Glazing bars in an arched opening, its sill at the origin."""
    o = dict(solid=False)
    for x in (-w / 2 + .09, 0, w / 2 - .09): m.box((.18 if x else .12, h - (arch * .75 if x else .05), .12), color, PLAIN, 0, pos=(x, (h - (arch * .75 if x else .05)) / 2, 0), **o)
    for k in range(1, 4): m.box((w, .10, .10), color, PLAIN, 0, pos=(0, k * (h - arch) / 3, 0), **o)
    m.box((w, .2, .14), color, PLAIN, 0, pos=(0, .1, 0), **o)


def house(m, L, tall, rng, dial, marks, up):
    W, D, H, y = 10.6, 9.0, 10.6 if tall else 7.6, 6.7
    o = dict(solid=False)
    battered(m, 13.4, 12.0, FOOT, 5.2, 3.0, WALL, ASHLAR, 6, 16)
    m.box((12.9, .8, 5.0), TRIM, STONE, .12, pos=(0, 5.5, 1.2), **o); m.box((13.5, .8, 6.0), TRIM, STONE, .14, pos=(0, 6.3, 1.3), **o)
    # two gates in stone frames at the foot, their lifting rods in brackets all the way up
    tilt = -math.degrees(math.atan(LEAN))
    ajar = 2.6                                              # all three pairs stand open tonight; the river goes out by the lowest
    for x in (-3.0, 3.0):
        with m.at((x, TOP, 3.0), pitch=tilt):
            m.box((3.2, 3.2, .20), '#0b0a09', PLAIN, 0, pos=(0, -33.9 + up, .06), **o)
            m.box((.30, 26.1 - up, .30), '#5a4034', METAL, 0, pos=(0, -13.55 + up / 2, .55), **o)          # as far as the gate's head, and no further
            for sx in (-1, 1): m.box((.34, 46, .36), PIER, STONE, .05, pos=(sx * 1.75, -23, .10), **o)
            for k in range(11):
                if k * 3.4 < 22 - up: m.box((1.3, .34, .62), '#4b4f52', METAL, .04, pos=(0, -2.4 - k * 3.4, .34), **o)
            m.box((3.2, 6.4, .5), '#6b4a38', METAL, .05, pos=(0, -32 + up + ajar, .32), **o)
            for k in range(5): m.box((3.4, .32, .3), '#4b3a30', METAL, .03, pos=(0, -34.6 + up + ajar + k * 1.3, .66), **o)
            m.box((4.6, 1.0, 1.0), TRIM, STONE, .1, pos=(0, -25.4 + up, .3), **o)          # clear of the gate when it's up
    with m.at((0, y, 1.2 - D / 2 + 2.4)):
        for yw, w, off, n in ((0, W, D / 2, 3), (90, D, W / 2, 2), (-90, D, W / 2, 2), (180, W, D / 2, 0)):
            with m.at((0, 0, 0), yaw=yw), m.at((-w / 2, 0, off)):
                xs = [w * (i + 1) / (n + 1) + (i - (n - 1) / 2) * .35 for i in range(n)]
                way = {90: 1, -90: 0}.get(yw)           # at either end one window goes down to the ground: a door, for whoever walks along the top
                m.wall(w, H, [(x - .85, 0 if i == way else 1.5, x + .85, 5.6, .85) for i, x in enumerate(xs)], .55, CREAM, CHALK, PLASTER, PLASTER, **o)
                for i, x in enumerate(xs):
                    if i == way:
                        m.box((1.74, 3.0, .12), '#3d5348', WOOD, .01, pos=(x, 1.5, -.42), **o); m.box((1.74, .24, .34), TRIM, STONE, .03, pos=(x, 3.1, -.30), **o); m.box((2.5, .34, 1.1), TRIM, STONE, .05, pos=(x, -.15, .50), **o)
                        for q in (-.41, .41):
                            for y_, h_ in ((.78, 1.0), (2.12, 1.2)): m.box((.62, h_, .05), '#4b6456', WOOD, .02, pos=(x + q, y_, -.35), **o)
                        with m.at((x, 3.2, -.42)): sash(m, 1.7, 2.4, .85)
                        with m.at((x, 3.2, -.60)): lamps_lit(m, 1.8, 2.5)
                        pr.arch(m, x, 4.75, .85, .85, 9, .48, -.11, .19, TRIM, None, rng, .035); continue
                    with m.at((x, 1.5, -.42)): sash(m, 1.7, 4.1, .85)
                    with m.at((x, 1.5, -.60)): lamps_lit(m, 1.8, 4.2)
                    m.box((2.3, .28, .6), TRIM, STONE, .05, pos=(x, 1.38, .06), **o)
                    pr.arch(m, x, 4.75, .85, .85, 9, .48, -.11, .19, TRIM, None, rng, .035)
                for a, b in (((-.25, xs[way] - .85), (xs[way] + .85, w + .25)) if way is not None else ((-.25, w + .25),)): m.box((b - a, .9, .34), PIER, STONE, .08, pos=((a + b) / 2, .45, .02), **o)
                m.box((w + .3, .34, .34), TRIM, STONE, .06, pos=(w / 2, 6.55, .0), **o)
                m.box((w + .9, .5, .9), TRIM, STONE, .1, pos=(w / 2, H - .1, .1), **o); m.box((w + 1.5, .36, 1.4), TRIM, STONE, .1, pos=(w / 2, H + .32, .1), **o)
                for k in range(int(H / .95)):
                    if 1.0 < k * .95 + .45 and abs(k * .95 + .45 - 6.55) > .3: m.box((1.25 if k % 2 else .85, .78, .24), pr.tint(PIER, rng), STONE, .05, pos=((1.25 if k % 2 else .85) / 2 - .1, k * .95 + .45, .02), **o); m.box((.85 if k % 2 else 1.25, .78, .24), pr.tint(PIER, rng), STONE, .05, pos=(w - (.85 if k % 2 else 1.25) / 2 + .1, k * .95 + .45, .02), **o)
        if tall:
            with m.at((0, 8.45, D / 2 + .30), pitch=90, scale=1.15): dial(m)
        # a hipped roof
        e, r, y1, y0 = .85, (W - D) / 2 + .9, H + 4.4, H + .45; X, Z = W / 2 + e, D / 2 + e
        for a, b, c, d in (((-X, y0, Z), (X, y0, Z), (r, y1, 0), (-r, y1, 0)), ((X, y0, -Z), (-X, y0, -Z), (-r, y1, 0), (r, y1, 0)), ((X, y0, Z), (X, y0, -Z), (r, y1, 0), (r, y1, 0)), ((-X, y0, -Z), (-X, y0, Z), (-r, y1, 0), (-r, y1, 0))):
            m.tiles(a, b, c, d, TERRA2, rng, .62, .80, var=.10); m.quad(a, b, c, d, '#7d4a34', TILE, solid=False)
        m.quad((-X, y0, -Z), (X, y0, -Z), (X, y0, Z), (-X, y0, Z), '#6b5844', WOOD, (0, -1, 0), solid=False)
        for sx in (-1, 1):
            for sz in (-1, 1): m.tube([(sx * X, y0 + .1, sz * Z), (sx * r, y1 + .1, 0)], .20, TERRA2, TILE, 6, **o)
            with m.at((sx * r, y1, 0)): m.lathe([(.34, 0), (.20, .3), (.12, .8), (.30, 1.1), (.12, 1.45), (.04, 2.4), (0, 2.5)], '#8a7a4c', METAL, 10, **o)
        m.tube([(-r, y1 + .1, 0), (r, y1 + .1, 0)], .22, TERRA2, TILE, 6, **o)
        marks.setdefault('dam', []).append([*map(float, m.point((0, H + .1, D / 2 + 1.3)))])
        marks.setdefault('spill', []).append([*map(float, m.point((0, 0, -D / 2 - 12)))])


def build(m, rng, dial, marks):
    o = dict(solid=False)
    for b in range(BAYS):
        t0, t1 = -48 + b * 96 / BAYS, -48 + (b + 1) * 96 / BAYS; p, q = at_t(t0), at_t(t1); d = q - p; L = float(np.linalg.norm(d)); c = (p + q) / 2
        yaw = math.degrees(math.atan2(-d[2], d[0]))
        with m.at((c[0], 0, c[2]), yaw=yaw):
            m.grid(lambda u, v: (lambda y: np.stack([(u - .5) * (L + .4 + (TOP - y) * .035), y, (TOP - y) * LEAN], -1))(FOOT + v * (TOP - FOOT)), 22, 34, WALL, ASHLAR, **o); aged(m, 1)
            m.box((L, .55, .7), TRIM, STONE, .1, pos=(0, 1.7, (TOP - 1.7) * LEAN + .1), **o); m.box((L, .4, .5), TRIM, STONE, .1, pos=(0, -13.0, (TOP + 13) * LEAN + .1), **o)
            n = 6; w = L / n
            with m.at((-L / 2, 3.6, 1.55)): m.wall(L, 2.3, [((i + .5) * w - .86, 0, (i + .5) * w + .86, 1.65, .86) for i in range(n)], 1.6, TRIM, PIER, STONE, STONE, False, **o)
            for i in range(n + 1): m.box((.62, .9, 1.0), TRIM, STONE, .08, pos=(-L / 2 + i * w, 3.3, 1.35), **o)
            m.box((L, .5, 8.0), TRIM, STONE, .08, pos=(0, 6.15, -2.0), **o)
            if b not in HOUSES:                       # a balustrade
                m.box((L, .24, .60), TRIM, STONE, .05, pos=(0, 6.52, 1.5), **o); m.box((L, .28, .66), TRIM, STONE, .06, pos=(0, 7.74, 1.5), **o)
                for i in range(n * 2): m.box((.36, 1.0, .36), PIER, STONE, .06, pos=(-L / 2 + (i + .5) * w / 2, 7.12, 1.5), **o)
                if b == 13:                           # the depth board: a mark every metre, a long one every five
                    with m.at((-1.0, TOP, 0), pitch=-math.degrees(math.atan(LEAN))):
                        k = math.hypot(1, LEAN); m.box((2.4, 33.5 * k, .2), '#26394a', PLASTER, .04, pos=(0, -4.4 * k - 14.75 * k, .12), **o)
                        for y in range(-29, 1): big = y % 5 == 0; m.box((1.7 if big else .9, .46 if big else .26, .1), '#f0ead8', PLASTER, 0, pos=(-.15 if big else -.55, (y - TOP) * k, .25), **o)
            else:
                house(m, L, HOUSES[b], rng, dial, marks, LIFT[b])
                for s in (-1, 1):                     # and as much of one as there's room for on either side of a house
                    r = L / 2 - 5.3; x = s * (5.3 + r / 2); m.box((r, .24, .60), TRIM, STONE, .05, pos=(x, 6.52, 1.5), **o); m.box((r, .28, .66), TRIM, STONE, .06, pos=(x, 7.74, 1.5), **o)
                    for i in range(2): m.box((.36, 1.0, .36), PIER, STONE, .06, pos=(x + (i - .5) * r / 2, 7.12, 1.5), **o)
    for b in range(BAYS + 1):                         # piers between the bays, a lamp on every other one
        if b in HOUSES or b - 1 in HOUSES: continue
        t = -48 + b * 96 / BAYS; p = at_t(t); d = at_t(t + .5) - at_t(t - .5); yaw = math.degrees(math.atan2(-d[2], d[0]))
        with m.at((p[0], 0, p[2]), yaw=yaw):
            battered(m, 3.6, 2.7, FOOT, 5.0, 1.9, PIER, ASHLAR, 1, 14, 1.1)
            for y, w, h, z in ((5.2, 3.2, .7, 2.0), (6.3, 2.5, 1.6, 1.75), (7.4, 3.1, .5, 1.75), (8.0, 2.4, .9, 1.75), (8.55, 2.9, .4, 1.75)): m.box((w, h, w + .4), TRIM if h < .75 else PIER, STONE, .10, pos=(0, y, z - .6), **o)
            if b % 2:
                with m.at((0, 8.75, 1.15)): m.lathe([(.55, 0), (.55, .35), (.26, .6), (.13, 1.0), (.10, 3.6), (.24, 3.8), (.24, 3.95)], '#33474a', METAL, 8, **o); m.ball(.46, '#8a6c40', GLOW, (0, 4.35, 0), 1, 10, 7, solid=False); m.lathe([(.5, 4.62), (.3, 4.85), (.06, 5.1), (0, 5.2)], '#33474a', METAL, 8, **o)
            else:
                with m.at((0, 8.75, 1.15)): m.lathe([(.7, 0), (.7, .2), (.35, .35), (.72, .9), (.62, 1.4), (0, 1.75)], TRIM, STONE, 10, **o)


def courses(m, a, b, c, d, color, rng):
    """A tiled slope a-b (eave) to d-c that is never seen from nearer than a hundred metres: real tiles would be a pixel wide there, and crawl. Flat rows, each a little proud of the next."""
    a, b, c, d = (np.asarray(q, float) for q in (a, b, c, d)); n = norm(np.cross(b - a, d - a)); nu, nv = max(2, round(np.linalg.norm(b - a) / 1.1)), max(2, round(np.linalg.norm(d - a) / .65)); at = lambda u, v, h: (a + (b - a) * u) * (1 - v) + (d + (c - d) * u) * v + n * h; P, C = [], []
    for j in range(nv):
        for i in range(nu):
            p, q, r, s = at(i / nu, j / nv, .10), at((i + 1) / nu, j / nv, .10), at((i + 1) / nu, (j + 1) / nv, .02), at(i / nu, (j + 1) / nv, .02); lo, lo_ = p - n * .10, q - n * .10; t = pr.tint(color, rng, .90, 1.08); P += [[p, q, r], [p, r, s], [lo, lo_, q], [lo, q, p]]; C += [t, t, t * .7, t * .7]
    P = np.array(P); f = norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])); m.tris(P, np.repeat(f[:, None], 3, 1), np.repeat(np.array(C)[:, None], 3, 1), TILE, solid=False)

def cottage(m, i, rng, homes, lies):
    """Six metres by five; the windows are where the lights go on."""
    o = dict(solid=False); c = [CHALK, CREAM, ROSE, OCHRE][i % 4]; sh = [BLUE, SAGE, '#7a3b35', '#e0dccb'][(i * 7 + 1) % 4]
    m.box((6.1, 3.0, 4.7), STN2, STONE, .04, pos=(0, -1.5, 0), **o); m.box((6, 3.4, 4.6), c, PLASTER, .04, pos=(0, 1.2, 0), **o); m.box((6.16, .7, 4.76), STN2, STONE, .06, pos=(0, .1, 0), **o)
    tile, under = ((TERRA2 if i % 3 else '#a8583a', '#8a4b34'), ('#77797c', '#55595e'), ('#9c7f55', '#6f5a3c'))[1 if i % 5 == 3 else 2 if i % 7 == 4 else 0]          # a few in slate or thatch
    for sx in (-1, 1): m.tris([[(sx * 3, 2.8, -2.3 * sx), (sx * 3, 2.8, 2.3 * sx), (sx * 3, 4.45, 0)][::-1]], [[(sx, 0, 0)] * 3], c, PLASTER, solid=False)
    for a, b, d, e in (((-3.35, 2.68, 2.75), (3.35, 2.68, 2.75), (3.35, 4.62, 0), (-3.35, 4.62, 0)), ((3.35, 2.68, -2.75), (-3.35, 2.68, -2.75), (-3.35, 4.62, 0), (3.35, 4.62, 0))):
        courses(m, a, b, d, e, tile, rng); m.quad(*[np.array(q) - (0, .14, 0) for q in (b, a, e, d)], '#5b4636', WOOD, solid=False)
    m.barrels((-3.45, 4.66, 0), (3.45, 4.66, 0), np.array((0, 0, 1.)), np.array((0, 1., 0)), tile, np.random.default_rng(62), .17, .6, (-14, 194))
    x = -1.9 if i % 2 else 1.9; m.box((.74, 1.9, .74), STN, STONE, .05, pos=(x, 4.6, .55), **o); m.box((.92, .18, .92), STN2, STONE, .04, pos=(x, 5.5, .55), **o)
    for q in (-.17, .17): m.box((.2, .42, .2), '#b9623a', TILE, .02, pos=(x + q, 5.78, .55), **o)
    door = 0.0
    m.box((1.16, 2.18, .10), STN, STONE, .03, pos=(door, .95, 2.33), **o); m.box((.92, 2.0, .10), sh, WOOD, .01, pos=(door, .88, 2.38), **o); m.box((1.5, .2, .8), STN2, STONE, .04, pos=(door, -.12, 2.6), **o)
    for q in (-1.85, 1.85):
        m.box((1.06, 1.26, .08), CHALK, PLAIN, .02, pos=(q, 1.6, 2.32), **o); m.box((.86, 1.06, .06), '#2b3336', GLASS, .01, pos=(q, 1.6, 2.35), **o); m.box((.07, 1.06, .05), CHALK, PLAIN, 0, pos=(q, 1.6, 2.38), **o); m.box((.86, .07, .05), CHALK, PLAIN, 0, pos=(q, 1.75, 2.38), **o); m.box((1.3, .14, .3), STN, STONE, .02, pos=(q, .9, 2.38), **o)
        for s in (-1, 1): m.box((.46, 1.22, .07), sh, WOOD, .01, pos=(q + s * .78, 1.6, 2.36), **o)
        homes.append([*map(float, m.point((q, 1.6, 2.4)))])
    if i % 3 == 0:                                    # a lean-to at one end
        s = 1 if i % 2 else -1; m.box((2.0, 2.0, 3.4), pr.tint(c, rng), PLASTER, .04, pos=(s * 3.9, .6, -.3), **o); a, b, d, e = (4.95, 1.5, 1.6), (4.95, 1.5, -2.2), (2.95, 2.5, -2.2), (2.95, 2.5, 1.6)
        F = [(-p[0], p[1], p[2]) for p in (b, a, e, d)] if s < 0 else (a, b, d, e); courses(m, *F, tile, rng)
    for k in range(9): x, z = -6.4 + k * .64, 4.6 + .25 * math.sin(k); q = m.point((x, 0, z)); m.box((.62, .55 + .1 * (k % 2), .34), pr.tint(STN2, rng), STONE, .08, pos=(x, (float(lies(q[0], q[2])) - q[1]) / 1.5 + .17, z), **o)          # a bit of garden wall
