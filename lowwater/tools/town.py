"""The drowned town. y = 0 is the full lake. North (-z) is uphill and the home
shore, south (+z) runs down to the old river, the dam is east, the sun sets west."""
import sys, math, json, os
from multiprocessing import Pool
import numpy as np
from kit import *

UPPER, SQUARE, LOWER, QUAY, RIVER = -10.5, -17.5, -21.5, -25.0, -28.0
FLOOD = 0.0
STEPS = [(-24, UPPER, SQUARE), (16, SQUARE, LOWER), (35, LOWER, QUAY)]
RAMP = (-46.0, -36.0)      # the Long Hill, x range
EAST = 44.0

CREAM, ROSE, OCHRE, CHALK, SAGE, SKY = '#ecd8b2', '#dd9f86', '#e0ae5c', '#efe7d6', '#b3ba94', '#a9c0c4'
STN, STN2, DARK = '#c2b091', '#a3967f', '#5b5348'
WOODC, WOODD, WOODL = '#7c5a3e', '#523b2b', '#a88159'
BLUE, GREEN, MUST, PLUM = '#2e74a8', '#3f7562', '#c98f34', '#77506b'
TERRA, TERRA2, SLATE = '#c4613c', '#a84f35', '#5f6b74'
SILT, WEEDC, WEEDL = '#8a7f63', '#3f7350', '#86a04a'


def hill(z): return UPPER - (z + 40) * 0.1726


def terrace(z):
    y = UPPER
    for s, _, lo in STEPS: y = np.where(z > s + (-0.5 if lo == LOWER else 0.5), lo, y)       # the arches run back under the square
    return y


def smooth(a, b, x):
    t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def height(x, z):
    x, z = np.asarray(x, float), np.asarray(z, float)
    p = np.stack([x * 0.045, z * 0 + 3.1, z * 0.045], -1)
    n = (fbm(p) - 0.5)
    wild = hill(z) + n * 4.5
    river = RIVER - .2 + n * 1.0
    wild = np.where(z > 40, wild + (river - wild) * smooth(44, 54, z), wild)
    south = RIVER - .2 + np.maximum(0, z - 66) * 0.185 + n * 5
    wild = np.where(z > 62, np.maximum(wild, south) * smooth(62, 72, z) + river * (1 - smooth(62, 72, z)), wild)
    far = smooth(-90, -130, z)
    wild = wild + far * 9 + smooth(222, 320, z) * 16
    y = wild
    town = (x > RAMP[0] - 14) & (x < EAST + 0.5) & (z > -62) & (z < 50.5)
    r = hill(z)
    t = terrace(z)
    # the ramp eases level where it meets each terrace
    for zc, yc in ((-40, UPPER), (0.5, SQUARE), (23.7, LOWER), (44, QUAY)):
        r = np.where(np.abs(z - zc) < 5, yc + (r - yc) * smooth(1.5, 5, np.abs(z - zc)), r)
    street = np.where(x < RAMP[1] + 0.5, r, t)
    # houses west of the ramp stand on their own ground
    edge = np.minimum.reduce([smooth(RAMP[0] - 14, RAMP[0] - 9, x), smooth(-64, -58, z) + (z > -58), 1 - smooth(50, 51, z)])
    y = np.where(town, wild + (street - wild) * np.clip(edge, 0, 1), y)
    e = smooth(EAST + 0.5, EAST + 16, x)
    y = np.where((x >= EAST + 0.5) & (z > -62) & (z < 50.5), t + (wild - t) * e, y)
    return y


# ------------------------------------------------------------------ parts ---
def window(m, x, y, w, h, shut, rng, glass=True, arch=0.0, frame=CHALK):
    """In a wall's local frame; the opening's lower left is (x, y)."""
    with m.at((x + w / 2, y, 0)):
        s = m.solid; m.solid = False
        m.box((w + 0.34, 0.12, 0.30), STN, STONE, pos=(0, -0.05, 0.04))
        if arch == 0: m.box((w + 0.3, 0.2, 0.16), STN, STONE, pos=(0, h + 0.09, 0.0))
        for sx in (-1, 1): m.box((0.13, h + 0.04, 0.13), STN, STONE, pos=(sx * (w / 2 + 0.05), h / 2, 0.0))
        m.box((0.05, h, 0.06), frame, WOOD, 0.01, pos=(0, h / 2, -0.2))
        for q in (0.36, 0.7): m.box((w, 0.045, 0.05), frame, WOOD, 0.01, pos=(0, h * q, -0.2))
        for sx in (-1, 1): m.box((0.06, h, 0.07), frame, WOOD, 0.01, pos=(sx * (w / 2 - 0.03), h / 2, -0.2))
        for q in (0.03, h - 0.03): m.box((w, 0.06, 0.07), frame, WOOD, 0.01, pos=(0, q, -0.2))
        if glass:
            m.quad((-w / 2, 0, -0.21), (w / 2, 0, -0.21), (w / 2, h, -0.21), (-w / 2, h, -0.21), '#26363c', GLASS, (0, 0, 1))
        if shut:
            for sx in (-1, 1):
                if rng.random() < 0.08: continue
                ang = rng.choice([4, 9, 16, 38]) if rng.random() < 0.8 else 150
                with m.at((sx * (w / 2 + 0.06), 0, 0.09), yaw=-sx * ang, roll=rng.normal(0, 1.2)):
                    sw = w / 2 - 0.02
                    m.box((sw, h, 0.045), shut, WOOD, 0.012, pos=(sx * sw / 2, h / 2, 0))
                    for q in np.arange(0.17, h - 0.1, 0.17): m.box((sw - 0.14, 0.07, 0.05), shut, WOOD, 0.012, pos=(sx * sw / 2, q, 0.018))
        m.solid = s


def plank_door(m, x, y, w, h, color, ang, rng, solid=True):
    """Hinged on the left of the opening, opening inwards."""
    with m.at((x + 0.02, y, -0.18), yaw=ang):
        n = 5
        for i in range(n): m.box((w / n - 0.008, h - 0.03 - 0.02 * rng.random(), 0.06), color, WOOD, 0.012, pos=((i + .5) * w / n, h / 2, 0), solid=solid)
        for q in (0.35, h * 0.55, h - 0.35): m.box((w - 0.1, 0.13, 0.05), color, WOOD, 0.012, pos=(w / 2, q, 0.045), solid=False)
        m.ball(0.045, MUST, METAL, (w - 0.12, 1.0, 0.09), solid=False)


def quoins(m, w, d, h, sides=((-1, 1), (1, 1), (-1, -1), (1, -1))):
    for sx, sz in sides:
        y, k = 0.6, 0
        while y < h - 0.2:
            a, b = (0.62, 0.36) if k % 2 else (0.36, 0.62)
            m.box((a, 0.36, b), STN if k % 3 else STN2, STONE, 0.035, pos=(sx * (w / 2 - a / 2 + 0.05), y + 0.19, sz * (d / 2 - b / 2 + 0.05)), solid=False)
            y += 0.40; k += 1


def weeds(m, pts, rng, n, length=(0.5, 1.6), width=0.045, color=WEEDC, hang=False):
    """Ribbons of waterweed. sway = how far along the blade."""
    pts = np.asarray(pts, float)
    P, N, S, C = [], [], [], []
    root, big = None, 1.0
    for b in range(n):
        if b % 14 == 0: root, big = pts[rng.integers(len(pts))], rng.uniform(.5, 1.15)
        p = root + rng.normal(0, 0.13, 3) * (1, 0.0, 1)
        L = rng.uniform(*length) * big; a = rng.uniform(0, 6.28); w = width * rng.uniform(0.6, 1.4)
        side = np.array([math.cos(a), 0, math.sin(a)]); lean = np.array([-math.sin(a), 0, math.cos(a)]) * rng.uniform(-0.5, 0.5)
        tint = (rgb(color) * (1 - (t := rng.random() * 0.8)) + rgb(WEEDL) * t) * rng.uniform(0.7, 1.2)
        k = 4; pr = []
        for i in range(k + 1):
            q = i / k
            c = p + (np.array([0, -1.0, 0]) if hang else np.array([0, 1 - 0.35 * q, 0])) * L * q + lean * L * q * q
            pr.append((c - side * w * (1 - q * 0.8) * (0.7 + 0.6 * math.sin(q * 5)) / 1, c + side * w * (1 - q * 0.8), q))
        nn = norm(np.array([lean[0], 0.8, lean[2]]) + np.cross(side, [0, 1, 0]) * 0.6)
        for i in range(k):
            a0, b0, s0 = pr[i]; a1, b1, s1 = pr[i + 1]
            for tri, s in (((a0, b0, b1), (s0, s0, s1)), ((a0, b1, a1), (s0, s1, s1))):
                P.append(tri); S.append([v * L * (-1 if hang else 1) for v in s]); N.append([nn] * 3); C.append([tint * (0.55 + 0.45 * q) for q in s])
    if P: m.tris(P, N, np.array(C), WEED, np.array(S), False)


def furniture(m, kind, rng):
    w = lambda *a, **k: m.box(*a, **k)
    if kind == 'table':
        w((1.5, 0.07, 0.8), WOODL, WOOD, pos=(0, 0.76, 0))
        for x in (-.65, .65):
            for z in (-.32, .32): w((0.08, 0.74, 0.08), WOODC, WOOD, 0.015, pos=(x, .37, z), taper=1.2)
        w((1.3, .1, .05), WOODC, WOOD, .01, pos=(0, .67, .3)); w((1.3, .1, .05), WOODC, WOOD, .01, pos=(0, .67, -.3))
    elif kind == 'chair':
        w((0.44, 0.05, 0.42), WOODL, WOOD, pos=(0, 0.45, 0))
        for x in (-.18, .18):
            w((0.05, 0.45, 0.05), WOODC, WOOD, 0.01, pos=(x, .22, .17)); w((0.05, 0.98, 0.05), WOODC, WOOD, 0.01, pos=(x, .49, -.18))
        for y in (.62, .76, .9): w((0.38, 0.07, 0.03), WOODC, WOOD, 0.01, pos=(0, y, -.18))
    elif kind == 'bed':
        w((1.0, .3, 2.0), CHALK, CLOTH, .1, pos=(0, .5, 0)); w((.9, .16, .4), SKY, CLOTH, .07, pos=(0, .7, -.75))
        w((1.04, .1, 1.2), PLUM, CLOTH, .05, pos=(0, .66, .38))
        w((1.1, 1.05, .08), WOODC, WOOD, pos=(0, .52, -1.03)); w((1.1, .7, .08), WOODC, WOOD, pos=(0, .35, 1.03)); w((1.06, .16, 2.0), WOODC, WOOD, pos=(0, .3, 0))
    elif kind == 'shelf':
        for x in (-.7, .7): w((.06, 2.0, .34), WOODC, WOOD, .015, pos=(x, 1.0, 0))
        for y in (.12, .6, 1.08, 1.56, 1.97): w((1.4, .05, .34), WOODL, WOOD, .012, pos=(0, y, 0))
        w((1.4, 2.0, .03), WOODD, WOOD, .005, pos=(0, 1.0, -.17))
        for y in (.15, .63, 1.11, 1.59):
            x = -.6
            while x < .55:
                h = rng.uniform(.14, .32); t = rng.uniform(.05, .12)
                if rng.random() < .6: w((t, h, .2), rng.choice([PLUM, GREEN, OCHRE, SKY, CREAM, ROSE]), CLOTH, .012, pos=(x, y + h / 2, 0), solid=False)
                elif rng.random() < .5:
                    with m.at((x, y, 0)): m.lathe([(0, 0), (.05, .01), (.065, .08), (.03, .15), (.035, .2)], rng.choice([SAGE, CREAM, SKY]), PLAIN, 8, solid=False)
                x += t + rng.uniform(.01, .16)
    elif kind == 'stove':
        w((.9, .85, .6), '#4b4f55', METAL, .04, pos=(0, .45, 0)); w((1.0, .06, .7), '#3c4046', METAL, pos=(0, .9, 0))
        w((.36, .3, .03), '#5f656c', METAL, pos=(-.18, .5, .31)); m.tube([(.3, .9, -.15), (.3, 2.95, -.15)], .08, '#4b4f55', METAL)
        with m.at((-.2, .93, 0)): m.lathe([(0, 0), (.15, 0), (.16, .16), (.17, .17), (0, .19), (.02, .23), (0, .24)], BLUE, METAL, 12, solid=False)
    elif kind == 'counter':
        w((2.6, .95, .55), GREEN, WOOD, .03, pos=(0, .48, 0)); w((2.8, .07, .7), WOODL, WOOD, pos=(0, .98, 0))
        for i in range(4): w((.55, .7, .03), '#4d8871', WOOD, .015, pos=(-.96 + i * .64, .5, .285), solid=False)
    elif kind == 'barrel':
        m.lathe([(0, 0), (.27, 0), (.33, .25), (.345, .45), (.33, .65), (.27, .9), (.24, .9), (.24, .86), (0, .86)], WOODC, WOOD, 14)
        for y in (.12, .3, .62, .79): m.tube([((.335 - .13 * abs(y - .45)) * math.cos(a), y, (.335 - .13 * abs(y - .45)) * math.sin(a)) for a in np.linspace(0, 6.2832, 17)], .018, '#54514e', METAL, 5, solid=False)
    elif kind == 'crate':
        s = .62
        w((s, s, s), WOODC, WOOD, .02, pos=(0, s / 2, 0))
        for z in (-1, 1):
            for y in (.06, s - .06): w((s + .04, .1, .04), WOODL, WOOD, .012, pos=(0, y, z * s / 2), solid=False)
            for x in (-1, 1): w((.1, s, .04), WOODL, WOOD, .012, pos=(x * (s / 2 - .04), s / 2, z * s / 2), solid=False)
        for x in (-1, 1):
            for y in (.06, s - .06): w((.04, .1, s), WOODL, WOOD, .012, pos=(x * s / 2, y, 0), solid=False)
    elif kind == 'bench':
        w((1.6, .07, .4), WOODL, WOOD, pos=(0, .45, 0)); w((1.6, .22, .05), WOODL, WOOD, pos=(0, .78, -.2))
        for x in (-.65, .65): w((.1, .45, .36), '#4b4f55', METAL, pos=(x, .22, 0)); w((.07, .5, .06), '#4b4f55', METAL, pos=(x, .66, -.2))


def house(m, x, z, base, w, d, n, yaw, wall, roof=TERRA, shut=GREEN, seed=0, door=0.5, inside=None,
          ridge='x', holes=(), chimney=True, balcony=False, sign=None, sh=2.9, door_color=None, back=True):
    """Front faces local +z. `door` is where along the front, 0..1, or None."""
    rng = np.random.default_rng(seed)
    start = len(m.P)
    c0 = len(m.col)
    H = n * sh; T = .35
    inner = CHALK if inside else DARK
    shell = Mesh.at
    with m.at((x, base, z), yaw=yaw):
        doors = []
        for side, (L, yw, off) in enumerate([(w, 0, d / 2), (d, 90, w / 2), (w, 180, d / 2), (d, -90, w / 2)]):
            with m.at((0, 0, 0), yaw=yw):
                with m.at((-L / 2, 0, off)):
                    ops, wins = [], []
                    k = max(1, int((L - .9) // 2.05))
                    xs = [L * (i + 1) / (k + 1) for i in range(k)] if k > 1 else [L / 2]
                    dx = None
                    if side == 0 and door is not None:
                        dx = min(xs, key=lambda q: abs(q - door * L))
                    for f in range(n):
                        for q in xs:
                            if f == 0 and q == dx:
                                ops.append((q - .58, 0, q + .58, 2.3, .4)); doors.append((q - L / 2, off)); continue
                            if side in (1, 3) and rng.random() < .35: continue
                            if side == 2 and (not back or rng.random() < .25): continue
                            ww, wh, y0 = (.95, 1.35, f * sh + .95) if f < n - 1 or n == 1 else (.8, 1.05, f * sh + 1.0)
                            if inside and f == 0: ww, wh, y0 = 1.05, 1.4, .95
                            ops.append((q - ww / 2, y0, q + ww / 2, y0 + wh)); wins.append((q - ww / 2, y0, ww, wh))
                    m.wall(L, H, ops, T, wall, inner)
                    for (a, b, ww, wh) in wins: window(m, a, b, ww, wh, shut if rng.random() < .85 else None, rng, glass=not (inside and rng.random() < .8))
                    if dx is not None:
                        q0 = dx - .58
                        for sx in (-1, 1): m.box((.2, 2.1, .22), STN, STONE, pos=(dx + sx * .68, 1.02, 0), solid=False)
                        for i in range(7):       # voussoirs
                            an = math.radians(180 - (i + .5) * 180 / 7)
                            with m.at((dx + .69 * math.cos(an), 1.92 + .5 * math.sin(an), 0), roll=math.degrees(an) - 90): m.box((.29, .24, .24), STN if i != 3 else CHALK, STONE, .03, solid=False)
                        m.box((1.5, .14, .5), STN2, STONE, pos=(dx, .0, .2))
                        plank_door(m, q0, 0.05, 1.16, 2.22, door_color or shut, 72 if inside else 0, rng, solid=not inside)
                    # plinth, string courses
                    segs = [(0, L)] if dx is None else [(0, dx - .78), (dx + .78, L)]
                    for a, b in segs: m.box((b - a, .6, .14), STN2, STONE, .04, pos=((a + b) / 2, .3, .02), solid=False)
                    for f in range(1, n): m.box((L + .06, .11, .09), STN, STONE, .025, pos=(L / 2, f * sh, .02), solid=False)
                    # stains of bare brick where plaster has gone
                    for _ in range(int(rng.integers(1, 4))):
                        px, py = rng.uniform(.8, L - .8), rng.uniform(.7, H - .8)
                        if any(o[0] - .5 < px < o[2] + .5 and o[1] - .4 < py < o[3] + .4 for o in ops): continue
                        for r in range(3):
                            for c in range(int(rng.integers(1, 4))):
                                m.box((.34, .13, .05), '#b06a4c', STONE, .02, pos=(px + c * .36 - .3 + (r % 2) * .17, py + r * .15, .0), solid=False)
        quoins(m, w, d, H)
        # floors and what is in them
        for f in range(n + (0 if inside else 1)):
            if inside and f > 0: continue
            if not inside and f in range(1, n): continue
            m.quad((-w / 2, f * sh + .03, d / 2), (w / 2, f * sh + .03, d / 2), (w / 2, f * sh + .03, -d / 2), (-w / 2, f * sh + .03, -d / 2), WOODC if inside else DARK, WOOD, (0, 1, 0))
        if inside: rooms(m, w, d, n, sh, inside, rng)
        # roof
        over, pitch = .5, math.radians(31)
        L, D = (w, d) if ridge == 'x' else (d, w)
        with m.at((0, H, 0), yaw=0 if ridge == 'x' else 90):
            rise = (D / 2) * math.tan(pitch)
            for sx in (-1, 1):
                P = [[(sx * L / 2, 0, -D / 2), (sx * L / 2, 0, D / 2), (sx * L / 2, rise, 0)]]
                m.tris(P, [[(sx, 0, 0)] * 3], wall, PLASTER); m.tris(np.array(P) - np.array([sx * T, 0, 0]), [[(-sx, 0, 0)] * 3], inner, PLASTER)
                m.lathe([(0, 0)] , wall) if False else None
            for sz in (-1, 1):
                ez, ey = sz * (D / 2 + over), -over * math.tan(pitch)
                a, b = (-L / 2 - over * .7, ey, ez), (L / 2 + over * .7, ey, ez)
                c, e = (b[0], rise + .06, 0), (a[0], rise + .06, 0)
                if sz < 0: a, b, c, e = b, a, e, c
                hs = [h for h in holes if h[3] == sz]
                m.tiles(a, b, c, e, roof, rng, holes=[h[:3] for h in hs])
                nrm = (0, math.cos(pitch), sz * math.sin(pitch))
                if not hs: m.quad(a, b, c, e, np.asarray(rgb(roof)) * .7, WOOD, nrm)
                if not hs: m.quad(*(np.array(q) - np.array(nrm) * .1 for q in (b, a, e, c)), WOODC, WOOD, -np.array(nrm), solid=False)
                k = int(L // .75)
                for i in range(k + 1):              # rafters show at the eaves, and through the holes
                    rx = -L / 2 + i * L / k
                    p0, p1 = np.array((rx, ey - .02, ez * .985)), np.array((rx, rise - .1, 0))
                    mid = (p0 + p1) / 2
                    with m.at(mid, pitch=math.degrees(pitch) * sz): m.box((.1, .14, np.linalg.norm(p1 - p0)), WOODD, WOOD, .015, solid=False)
                m.box((L + over * 1.4, .16, .05), WOODD, WOOD, .015, pos=(0, ey + .02, ez), solid=False)
            m.tube([(-L / 2 - over * .7, rise + .1, 0), (0, rise + .06, 0), (L / 2 + over * .7, rise + .1, 0)], .13, roof, TILE, 8, solid=False)
            if chimney:
                cx = L * .28 * (1 if rng.random() < .5 else -1)
                with m.at((cx, rise * .62, D * .16)):
                    m.box((.7, 1.9, .55), wall, PLASTER, .03, pos=(0, .75, 0)); m.box((.86, .14, .7), STN, STONE, pos=(0, 1.72, 0), solid=False)
                    for q in (-.17, .17):
                        with m.at((q, 1.78, 0)): m.lathe([(.11, 0), (.09, .3), (.12, .34), (.07, .34)], TERRA2, TILE, 9, solid=False)
        if balcony:
            with m.at((0, sh - .02, d / 2)):
                m.box((2.6, .14, 1.0), STN, STONE, pos=(0, 0, .5))
                for q in (-1, 1):
                    m.box((.16, .3, .6), STN2, STONE, pos=(q * .95, -.2, .3), solid=False)
                for i in range(15): m.tube([(-1.22 + i * .174, .06, .94), (-1.22 + i * .174, .95, .94)], .014, '#3a4147', METAL, 5, solid=False)
                m.tube([(-1.25, .97, 0), (-1.25, .97, .95), (1.25, .97, .95), (1.25, .97, 0)], .028, '#3a4147', METAL, 6, solid=False)
                m.box((2.5, .9, .03), '#3a4147', METAL, pos=(0, .5, 5000), solid=False) if False else None
        if sign:
            sx = (door - .5) * w + 1.5
            with m.at((sx, 2.75, d / 2)):
                m.tube([(0, .32, 0), (0, .36, .5), (0, .3, 1.0)], .02, '#3a4147', METAL, 6, solid=False)
                with m.at((0, 0, .58), roll=0): sign(m)
        eave = [(q, H - .05, d / 2 + .42) for q in np.linspace(-w / 2, w / 2, 12)]
        weeds(m, eave, rng, 36, (.3, 1.3), .03, hang=True)
        weeds(m, [(q, .05, d / 2 + .25) for q in np.linspace(-w / 2, w / 2, 20)] + [(w / 2 + .2, .05, q) for q in np.linspace(-d / 2, d / 2, 20)], rng, 60, (.25, .9))
    lean = rng.normal(0, .012, 2)
    def bend(p):
        q = p.copy(); hh = p[:, 1] - base
        w1 = (np.stack([fbm(p * .35 + 5, 2), fbm(p * .35 + 25, 2), fbm(p * .35 + 45, 2)], 1) - .5) * .22
        w1[:, 1] *= .6
        q += w1 * np.clip(hh / 1.5, 0, 1)[:, None]
        q[:, 0] += lean[0] * hh; q[:, 2] += lean[1] * hh
        return q
    m.warp(bend, start)
    for i in range(c0, len(m.col)): m.col[i] = bend(m.col[i].reshape(-1, 3)).reshape(-1, 3, 3)


MARKS = {'cupboards': [], 'finds': {}, 'lamps': [], 'rooms': {}}


def mark(m, kind, name, p, yaw=0):
    q = m.point(p); R = m.stack[-1][0]
    MARKS[kind][name] = [*map(float, q), float(math.degrees(math.atan2(R[0, 2], R[2, 2])) + yaw)]


def rooms(m, w, d, n, sh, kind, rng):
    iw, idp = w / 2 - .4, d / 2 - .4
    H = n * sh
    f = lambda k, x, z, yaw=0: (lambda c: c)(put(m, k, x, z, yaw, rng))
    mark(m, 'rooms', kind, (0, 0, 0))
    if n > 1:      # an upstairs gallery across the back, with a stair up the side
        gz = 0.2
        m.box((w - .7, .16, idp + gz), WOODC, WOOD, pos=(0, sh, -(idp - gz) / 2 - .02 + 0))
        for i in range(int((w - 1) // .8)): m.box((.12, .16, idp + gz), WOODD, WOOD, pos=(-iw + .4 + i * .8, sh - .15, -(idp - gz) / 2), solid=False)
        st, run = 13, .24
        for i in range(st):
            m.box((1.0, .06, run + .05), WOODL, WOOD, .015, pos=(iw - .52, (i + 1) * sh / st, gz + .1 + (st - i - .5) * run * .92), solid=False)
            m.box((1.0, sh / st, .03), WOODC, WOOD, .01, pos=(iw - .52, (i + .5) * sh / st, gz + .1 + (st - i) * run * .92), solid=False)
        top, bot = gz, gz + .1 + st * run * .92
        m.col.append(np.array([[m.point(q) for q in t] for t in (((iw - 1.02, sh + .08, top), (iw, sh + .08, top), (iw, 0, bot)), ((iw - 1.02, sh + .08, top), (iw, 0, bot), (iw - 1.02, 0, bot)))]))
        for q in np.linspace(-iw, iw - 1.15, 8): m.box((.06, .9, .06), WOODC, WOOD, .01, pos=(q, sh + .5, gz), solid=False)
        m.box((2 * iw - 1.1, .07, .09), WOODL, WOOD, pos=(-.55, sh + .97, gz))
    if kind == 'bakery':
        f('counter', -.6, .5); f('shelf', -iw + .75, -idp + .2); f('shelf', -iw + 2.3, -idp + .2)
        with m.at((iw - 1.5, 0, -idp + .7)):
            m.box((2.2, 1.9, 1.3), '#b98a63', STONE, .08, pos=(0, .95, 0)); m.box((.9, .5, .1), '#1d1a18', PLAIN, pos=(0, 1.15, .64), solid=False)
            for i in range(7):
                a = math.radians(180 - (i + .5) * 180 / 7)
                with m.at((.55 * math.cos(a), 1.32 + .32 * math.sin(a), .67), roll=math.degrees(a) - 90): m.box((.24, .2, .12), STN, STONE, .025, solid=False)
        f('barrel', -iw + .5, idp - .6); mark(m, 'finds', 'bakery', (-.6 - .8, 1.02, .5))
        with m.at((0, sh + .08, 0)): f('bed', -iw + .7, -idp + 1.2); f('table', .6, -idp + .6)
    elif kind == 'blue':
        f('table', -.5, .4); f('chair', -.5, 1.05, 180); f('chair', .75, .4, -90); f('stove', -iw + .6, -idp + .45); f('shelf', iw - 1.0, -idp + .2)
        mark(m, 'finds', 'blue', (-.2, .8, .4))
        with m.at((0, sh + .08, 0)): f('bed', -iw + .75, -idp + 1.2); f('crate', iw - 1.8, -idp + .5); mark(m, 'finds', 'blue_up', (iw - 1.8, .63, -idp + .5))
    elif kind == 'school':
        for i in range(2):
            for j in range(2): f('table', -1.5 + i * 2.3, .3 + j * 1.5); f('chair', -1.5 + i * 2.3, .95 + j * 1.5, 180)
        m.box((2.8, 1.3, .06), '#2f4a40', PLAIN, pos=(-.6, 1.6, -idp + .05)); m.box((2.95, .08, .12), WOODL, WOOD, pos=(-.6, .93, -idp + .08))
        f('counter', -.6, -idp + 1.2); mark(m, 'finds', 'school', (-.6, 1.02, -idp + 1.2))
    elif kind == 'apothecary':
        f('counter', 0, .3); f('shelf', -iw + .75, -idp + .2); f('shelf', 0, -idp + .2); f('shelf', iw - .75, -idp + .2)
        mark(m, 'finds', 'apothecary', (.7, 1.02, .3)); f('barrel', -iw + .5, idp - .5)
    elif kind == 'mill':
        with m.at((-.6, 0, -.6)):
            m.lathe([(0, 0), (1.25, 0), (1.25, .55), (1.1, .55), (1.1, .9), (0, .9)], STN, STONE, 20); m.tube([(0, .9, 0), (0, H - .3, 0)], .13, WOODC, WOOD, 8)
            with m.at((0, 2.3, 0)):
                m.lathe([(.9, 0), (1.0, 0), (1.0, .16), (.9, .16), (.9, 0)], WOODL, WOOD, 20)
                for i in range(20):
                    with m.at((0, 0, 0), yaw=i * 18): m.box((.12, .3, .12), WOODD, WOOD, .02, pos=(.95, -.1, 0), solid=False)
                for i in range(3):
                    with m.at((0, 0, 0), yaw=i * 60): m.box((1.9, .1, .12), WOODC, WOOD, pos=(0, .08, 0), solid=False)
        for q in ((-iw + .5, idp - .5), (-iw + 1.2, idp - .5), (-iw + .5, idp - 1.2)): f('barrel', *q)
        f('crate', iw - .6, -idp + .5); mark(m, 'finds', 'mill', (-.6 + .9, .93, -.6 + .3))


def put(m, k, x, z, yaw, rng):
    with m.at((x, .03, z), yaw=yaw + rng.normal(0, 2)): furniture(m, k, rng)


def sign_bread(m):
    m.box((.06, .5, .8), WOODC, WOOD, pos=(0, 0, 0), solid=False)
    m.tube([(.05, -.05, -.25), (.05, .03, 0), (.05, -.05, .25)], [.05, .1, .05], MUST, PLAIN, 8, solid=False, flat=.8)


def sign_mortar(m):
    m.box((.06, .6, .6), GREEN, WOOD, pos=(0, 0, 0), solid=False)
    m.box((.09, .34, .1), CHALK, PLAIN, .01, solid=False); m.box((.09, .1, .34), CHALK, PLAIN, .01, solid=False)


def lamp_post(m, x, y, z, seed=0, lit=False):
    with m.at((x, y, z), roll=(seed * 37 % 7 - 3) * .6):
        m.lathe([(.24, 0), (.24, .12), (.15, .2), (.12, .6), (.075, .75), (.06, 2.9), (.1, 3.0), (.05, 3.05)], '#3d4a50', METAL, 10)
        m.lathe([(.1, 3.08), (.19, 3.5)], '#e9c98a' if lit else '#5d6f70', GLASS, 6, solid=False)
        m.lathe([(.23, 3.5), (.16, 3.62), (.05, 3.74), (.03, 3.86), (0, 3.88)], '#3d4a50', METAL, 6, solid=False)
        for i in range(6):
            a = math.radians(i * 60); m.tube([(.1 * math.cos(a), 3.06, .1 * math.sin(a)), (.2 * math.cos(a), 3.52, .2 * math.sin(a))], .012, '#3d4a50', METAL, 4, solid=False)


def bandstand(m, x, y, z, rng):
    with m.at((x, y, z), yaw=22.5):
        R = 3.1
        P = lambda r, i, h: (r * math.cos(math.radians(45 * i)), h, r * math.sin(math.radians(45 * i)))
        m.lathe([(0, 0), (R + .5, 0), (R + .5, .3), (R + .15, .32), (R + .15, .68), (R + .3, .7), (R + .3, .82), (0, .82)], STN, STONE, 8)
        for i in range(8):
            p, q = np.array(P(R - .1, i, .82)), np.array(P(R - .1, i + 1, .82))
            with m.at(p):
                m.lathe([(.13, 0), (.13, .14), (.065, .2), (.055, 2.5), (.1, 2.62), (.05, 2.7)], '#4f7f7a', METAL, 8)
                for s in (-1, 1):                    # scrolled brackets under the eaves
                    d = norm((q if s > 0 else np.array(P(R - .1, i - 1, .82))) - p)
                    m.tube([d * .05 + (0, 1.95, 0), d * .16 + (0, 2.25, 0), d * .42 + (0, 2.45, 0), d * .75 + (0, 2.55, 0)], .022, '#4f7f7a', METAL, 5, solid=False)
                    m.tube([d * (.3 + .13 * math.cos(t)) + (0, 2.3 + .13 * math.sin(t), 0) for t in np.linspace(0, 6.28, 11)], .014, '#4f7f7a', METAL, 4, solid=False)
            d = q - p; mid = (p + q) / 2
            with m.at((mid[0], 0, mid[2]), yaw=-math.degrees(math.atan2(d[2], d[0]))):
                L = np.linalg.norm(d); m.box((L, .26, .09), '#4f7f7a', METAL, .015, pos=(0, 3.46, 0), solid=False); m.box((L + .1, .06, .16), CHALK, METAL, .012, pos=(0, 3.32, 0), solid=False)
                if i != 2:
                    m.box((L, .06, .07), '#4f7f7a', METAL, .012, pos=(0, 1.78, 0)); m.box((L, .04, .04), '#4f7f7a', METAL, .012, pos=(0, .98, 0), solid=False)
                    for j in range(9): m.box((.03, .8, .03), '#4f7f7a', METAL, .005, pos=(-L / 2 + (j + .5) * L / 9, 1.38, 0), solid=False)
                    m.box((L, .8, .04), DARK, METAL, 0, pos=(0, 1.38, 40), solid=False) if False else None
            a, b = np.array(P(R + .55, i, 3.45)), np.array(P(R + .55, i + 1, 3.45)); c, e = np.array(P(.75, i + 1, 4.85)), np.array(P(.75, i, 4.85))
            m.tiles(b, a, e, c, '#4f8a86' if i % 2 else '#5f9a90', rng, .3, .4); m.quad(b, a, e, c, WOODD, WOOD, solid=False); m.quad(a, b, c, e, WOODC, WOOD, solid=False)
        m.lathe([(.95, 4.75), (.95, 4.9), (.6, 5.05), (.5, 5.4), (.2, 5.75), (.1, 5.8), (.09, 6.2), (.2, 6.35), (.09, 6.5), (.02, 7.0), (0, 7.0)], MUST, METAL, 8, solid=False)
        with m.at((0, 0, 0), yaw=22.5):
            for i in range(3): m.box((1.7 , .2, .34), STN, STONE, .03, pos=(0, .1 + i * .2 + .06, R + .98 - i * .3), solid=False)
        m.col.append(np.array([[m.point(rot(22.5) @ np.array(q)) for q in t] for t in (((-.9, 0, R + 1.5), (.9, 0, R + 1.5), (.9, .82, R)), ((-.9, 0, R + 1.5), (.9, .82, R), (-.9, .82, R)))]))
        for i, a in enumerate((100, 160, 250)):
            with m.at((1.5 * math.cos(math.radians(a)), .82, 1.5 * math.sin(math.radians(a))), yaw=90 - a + 180, roll=0 if i != 1 else 88): furniture(m, 'chair', rng)
        mark(m, 'finds', 'bandstand', (.3, .84, -.4))
        weeds(m, [P(R + .5, i + j / 6, 3.35) for i in range(8) for j in range(6)], rng, 46, (.3, 1.1), .045, hang=True)


def dead_tree(m, x, y, z, s=1.0, seed=0, color='#8d7d6c', weedy=True):
    rng = np.random.default_rng(seed)
    tips = []
    def limb(p, d, L, r, k):
        n = 5; pts = [p]; dd = d
        for i in range(n):
            dd = norm(dd + rng.normal(0, .16, 3) + np.array([0, .05, 0])); pts.append(pts[-1] + dd * L / n)
        rr = np.linspace(r, r * .55, n + 1)
        m.tube(pts, rr, color, WOOD, 9 if k == 0 else 6, solid=k < 2)
        if k == 3: tips.extend(pts[2:]); return
        if k > 0: tips.extend(pts[3:])
        for j in range(int(rng.integers(2, 4)) + (k == 0)):
            q = pts[-1 - int(rng.integers(0, 2 + (k == 0)))]
            limb(q, norm(dd * .6 + rng.normal(0, .62, 3) + np.array([0, .25, 0])), L * rng.uniform(.55, .78), r * .5, k + 1)
    with m.at((x, y, z), scale=s):
        for i in range(6):
            a = i * 1.05 + rng.random() * .4
            m.tube([(0, .7, 0), (.35 * math.cos(a), .25, .35 * math.sin(a)), (.95 * math.cos(a), -.12, .95 * math.sin(a))], [.3, .2, .06], color, WOOD, 7, solid=False)
        limb(np.array([0, -.1, 0]), np.array([.08, 1, .04]), 3.2, .46, 0)
        if weedy: weeds(m, tips, rng, 420, (.4, 1.9), .032, hang=True)


def leaf_tree(m, x, y, z, s, seed, cols, tall=False, blobs=11):
    """A shore tree: overlapping clumps, lighter on top."""
    rng = np.random.default_rng(seed)
    with m.at((x, y, z), yaw=rng.random() * 360, scale=s):
        m.tube([(0, -.3, 0), (.05, 1.2, 0), (0, 2.6, .05)], [.22, .15, .1], WOODD, WOOD, 7, solid=False)
        n = min(blobs, 8) if tall else blobs
        for i in range(n):
            if tall: q = i / (n - 1); p = (rng.normal(0, .12), 1.0 + q * 6.2, rng.normal(0, .12)); r = 1.0 * math.sin(min(1, .25 + q * .9) * math.pi) ** .7 + .28
            else: a = rng.random() * 6.28; k = rng.random(); p = (math.cos(a) * 1.25 * k, 2.6 + rng.random() * 1.9, math.sin(a) * 1.25 * k); r = rng.uniform(.75, 1.25)
            j = len(m.P)
            c = rgb(cols[int(rng.integers(len(cols)))]) * rng.uniform(.85, 1.15)
            m.ball(r, c, WEED, p, 1.25 if tall else .85, 7, 5, solid=False)
            o = m.point(p)
            m.P[j] = m.P[j] + (m.P[j] - o) * ((fbm(m.P[j] * 1.7 + seed, 2) - .5)[..., None] * 1.1)


# ------------------------------------------------------------------ chunks ---
def ground():
    m = Mesh()
    def axis(lo, hi, far0, far1):
        a = list(np.arange(lo, hi + .01, 1.0)); s = 1.0; v = lo
        out = []
        while v > far0: s *= 1.16; v -= s; out.append(v)
        out = out[::-1] + a; s, v = 1.0, hi
        while v < far1: s *= 1.16; v += s; out.append(v)
        return np.array(out)
    X, Z = axis(-60, 60, -430, 430), axis(-62, 64, -170, 420)
    def f(u, v):
        x = X[np.round(u * (len(X) - 1)).astype(int)]; z = Z[np.round(v * (len(Z) - 1)).astype(int)]
        y = height(x, z)
        k = (np.abs(x) < 60) & (z < 52) & (z > -60)
        return np.stack([x, y + np.where(k, (fbm(np.stack([x, x * 0, z], -1) * .5) - .5) * .07 * smooth(8, 13, np.hypot(x - 2, z - 1)), 0), z], -1)
    def col(V):
        x, y, z = V[..., 0], V[..., 1], V[..., 2]
        n = fbm(np.stack([x * .09, y * .1, z * .09], -1))[..., None]; n2 = fbm(np.stack([x * .4, y * .1 + 9, z * .4], -1))[..., None]
        silt = rgb('#9a8b69') * (.75 + .5 * n) ; green = rgb('#5f7a4c') * (.7 + .6 * n2)
        c = silt + (green - silt) * np.clip((n2 - .47) * 6, 0, 1) * .75
        grass = rgb('#8f9a4a') * (.7 + .6 * n2) + rgb('#c08a4e') * np.clip((n - .5) * 3, 0, .5)
        c = c + (grass - c) * smooth(.3, 1.6, y)[..., None]
        beach = rgb('#d9c39a'); c = c + (beach - c) * (np.exp(-((y - .1) / .8) ** 2) * .8)[..., None]
        st = paved(x, z)[..., None]
        return c + (rgb('#a99a83') * (.8 + .4 * n2) - c) * st
    def kindy(P): return np.where(streets(P[..., 0], P[..., 2]).max(1) > .02, COBBLE, GROUND)
    # grid flips handedness (x, z), so face it up
    m.grid(f, len(X) - 1, len(Z) - 1, col, GROUND)
    m.N[0] = m.N[0] * np.sign(m.N[0][..., 1:2]); m.K[0] = kindy(m.P[0]).astype(float)
    m.S[0] = np.where((m.K[0] == COBBLE)[:, None], 1 - paved(m.P[0][..., 0], m.P[0][..., 2]), 0.0)      # how deep in silt the stones are
    # collision only near the town
    c = m.col[0]; mid = c.mean(1); m.col = [c[(np.abs(mid[:, 0]) < 95) & (mid[:, 2] < 90) & (mid[:, 2] > -125)]]
    rng = np.random.default_rng(3)
    # weed beds and stones on the silt
    p = np.stack([rng.uniform(-75, 75, 5200), np.zeros(5200), rng.uniform(-80, 82, 5200)], 1)
    keep = (paved(p[:, 0], p[:, 2]) < .1) & (fbm(p * .11 + 4) > .5); p = p[keep]; p[:, 1] = height(p[:, 0], p[:, 2])
    weeds(m, p[p[:, 1] < -1], rng, 9000, (.3, 1.1), .035)
    # and where the current left it in the town: along walls, in corners, over the drifts
    q = []
    for zc, w in ((-22.4, .8), (15.4, .8), (18.6, .8), (34.6, .8), (37.4, .8), (49.4, .8), (-10.6, 1.0), (-46.6, .8), (-37.4, .8), (27.2, .8)):
        n = 70; a = rng.uniform(-35, 43, n); q.append(np.stack([a, a * 0, zc + rng.normal(0, w * .5, n)], 1))
    for xc in (-45.4, -36.8): n = 60; a = rng.uniform(-48, 48, n); q.append(np.stack([xc + rng.normal(0, .4, n), a * 0, a], 1))
    a = rng.uniform((-36, 0, -22), (43, 0, 50), (900, 3)); q.append(a[(paved(a[:, 0], a[:, 2]) < .35)])
    q = np.concatenate(q); q = q[(np.abs(q[:, 0] - 14.2) > 3)]; q[:, 1] = height(q[:, 0], q[:, 2]) - .03
    weeds(m, q, rng, 9500, (.25, 1.0), .034)
    for i in range(170):
        x, z = rng.uniform(-110, 110), rng.uniform(-100, 110)
        if paved(x, z) > .05 or (-60 < x < 46 and -60 < z < 50): continue
        s = rng.uniform(.3, 1.6) * (1.6 if rng.random() < .1 else 1)
        rock(m, x, float(height(x, z)) + s * .1, z, s, i)
    return m


def rock(m, x, y, z, s, seed, color='#93897a'):
    with m.at((x, y, z), yaw=seed * 47):
        j = len(m.P); m.ball(s, color, STONE, (0, 0, 0), .62, 9, 6); o = m.point((0, 0, 0))
        d = (fbm((m.P[j] - o) / s * .9 + seed * 3.3, 2) - .5)[..., None] * 1.3
        m.P[j] = m.P[j] + (m.P[j] - o) * d; m.col[-1] = m.P[j]


def streets(x, z):
    x, z = np.asarray(x, float), np.asarray(z, float)
    r = lambda a, b, c, d: (np.minimum(smooth(a - .3, a + .3, x), 1 - smooth(b - .3, b + .3, x)) * np.minimum(smooth(c - .3, c + .3, z), 1 - smooth(d - .3, d + .3, z)))
    return np.maximum.reduce([r(-46, -36, -52, 50), r(-36, 44, -46, -37), r(-36, 44, -23, 16), r(-36, 44, 18, 28), r(-36, 44, 36, 50), r(11, 17, -38, -22)])


def paved(x, z):
    x, z = np.asarray(x, float), np.asarray(z, float)
    drift = smooth(.46, .62, fbm(np.stack([x * .13 + 7, x * 0 + 2.2, z * .13], -1)) + .10 * (np.abs(z - 15) < 2.5) + .08 * (np.abs(z + 11) < 2) - .16 * np.exp(-((x - 2) ** 2 + (z - 1) ** 2) / 90))
    return (1 - drift) * streets(x, z)


def retaining(m, x0, x1, z, lo, hi, rng, gaps=(), parapet=True, arches=False):
    """A battered stone wall along x facing +z, blocks and all."""
    H = hi - lo
    xs = [x0] + [q for g in gaps for q in g] + [x1]
    for a, b in zip(xs[::2], xs[1::2]):
        L = b - a
        holes = []
        if arches:
            k = max(1, int(L // 4.6)); holes = [(L * (i + .5) / k - 1.25, 0, L * (i + .5) / k + 1.25, min(3.0, H - .5), 1.1) for i in range(k)]
        with m.at((a, lo, z)):
            m.wall(L, H, holes, 1.1, STN, DARK, ASHLAR, STONE)
            for o in holes:
                c = (o[0] + o[2]) / 2
                m.quad((o[0], 0, -1.1), (o[2], 0, -1.1), (o[2], o[3], -1.1), (o[0], o[3], -1.1), '#4a443c', STONE, (0, 0, 1))
                if rng.random() < .65:                       # store doors, some of them left open
                    dc = rng.choice(['#5d8790', '#7f9a72', '#b5735a', '#b9a57a'])
                    for i in range(8):
                        if i > 3 and rng.random() < .25: continue
                        m.box((.29, o[3] - rng.uniform(0, .25), .06), np.asarray(rgb(dc)) * rng.uniform(.75, 1.1), WOOD, .012, pos=(o[0] + .16 + i * .305, o[3] / 2 - .1, -.62), solid=False)
                    for y in (.55, 1.75): m.box((2.4, .16, .05), WOODD, WOOD, .01, pos=(c, y, -.56), solid=False)
                for i in range(9):
                    an = math.radians(180 - (i + .5) * 20)
                    with m.at((c + 1.4 * math.cos(an), o[3] - 1.1 + 1.25 * math.sin(an), .02), roll=math.degrees(an) - 90): m.box((.47, .34, .3), STN, STONE, .04, solid=False)
            y, r = .25, 0
            while y < H - .2:                       # proud blocks, not everywhere
                x = .3 + (r % 2) * .4
                while x < L - .5:
                    bw = rng.uniform(.5, 1.0)
                    if rng.random() < .07 and x + bw < L and not any(o[0] - .5 < x + bw and x < o[2] + .5 and y < o[3] + .4 for o in holes):
                        m.box((bw, .4, .16), STN if rng.random() < .4 else STN2, STONE, .05, pos=(x + bw / 2, y + .1, rng.uniform(-.055, -.02)), solid=False)
                    x += bw + .04
                y += .46; r += 1
            if parapet:
                m.box((L, .8, .45), STN2, STONE, .05, pos=(L / 2, H + .4, -.3))
                k = max(1, round(L / 1.25))
                for i in range(k): m.box((L / k - .02, .16, .62), STN, STONE, .045, pos=((i + .5) * L / k, H + .87, -.3), solid=False)
            weeds(m, [(q, H * rng.uniform(.3, .95), .1) for q in np.linspace(0, L, 24)], rng, int(L * 6), (.4, 1.6), .032, hang=True)


def steps(m, x, z_top, y_top, y_bot, w, rng, run=.34, rise=.175):
    """Stairs going down towards +z from (x, y_top, z_top). Returns where they end."""
    n = round((y_top - y_bot) / rise); rise = (y_top - y_bot) / n
    for i in range(n):
        y = y_top - (i + 1) * rise
        m.box((w + rng.uniform(-.03, .03), .22, run + .07), STN if i % 4 else CREAM, STONE, .03, pos=(x + rng.normal(0, .012), y - .11 + rng.normal(0, .006), z_top + (i + .5) * run), solid=False)
        m.box((w, 1.0, run), STN2, STONE, .01, pos=(x, y - .7, z_top + (i + .5) * run), solid=False)
    z1 = z_top + n * run
    A, B, C, D = (x - w / 2, y_top, z_top - .1), (x + w / 2, y_top, z_top - .1), (x + w / 2, y_bot, z1), (x - w / 2, y_bot, z1)
    m.col.append(np.array([[m.point(q) for q in t] for t in ((A, D, C), (A, C, B))]))
    for sx in (-1, 1):                               # stepped side walls
        k = 5
        for i in range(k):
            a, b = i / k, (i + 1) / k
            yt = y_top + (y_bot - y_top) * a + .75
            m.box((.4, yt - y_bot + .5, (z1 - z_top) / k), STN2, STONE, .04, pos=(x + sx * (w / 2 + .2), (yt + y_bot - .5) / 2, z_top + (a + b) / 2 * (z1 - z_top)))
            m.box((.54, .14, (z1 - z_top) / k + .1), STN, STONE, .04, pos=(x + sx * (w / 2 + .2), yt + .05, z_top + (a + b) / 2 * (z1 - z_top)), solid=False)
    return z1


def tower(m, x, z, rng):
    """The church tower: belfry just clear of the full lake."""
    W, base = 5.2, SQUARE
    lv = [(0, 4.2), (4.2, 8.4), (8.4, 12.6)]
    with m.at((x, base, z)):
        for side in range(4):
            with m.at((0, 0, 0), yaw=side * 90):
                with m.at((-W / 2, 0, W / 2)):
                    ho = [(W / 2 - .85, 0, W / 2 + .85, 3.0, .85)] if side == 0 else []
                    ho += [(W / 2 - .3, y + 1.6, W / 2 + .3, y + 3.1, .3) for y in ((4.2,) if side in (0, 3) else (4.2, 8.4, 12.4))]
                    m.wall(W, 17.2, ho, .55, CREAM, CHALK, PLASTER, PLASTER)
                    bel = [(.95, .5, 2.3, 3.4, .66), (2.9, .5, 4.25, 3.4, .66)]
                    with m.at((0, 17.6, 0)): m.wall(W, 4.2, bel, .5, CREAM, CHALK, PLASTER, PLASTER)
                    for (y, h, o) in ((17.2, .4, .28), (21.8, .45, .36), (4.3, .18, .1), (9.0, .18, .1)):
                        m.box((W + 2 * o, h, .5 + o), STN, STONE, .06, pos=(W / 2, y + h / 2, o - .25 - o / 2 + 0), solid=False)
                    m.box((W + .2, 1.0, .3), STN2, STONE, .06, pos=(W / 2, .5, .02), solid=False) if side else [m.box((W / 2 - .9, 1.0, .3), STN2, STONE, .06, pos=(q, .5, .02), solid=False) for q in ((W / 2 - .9) / 2, W - (W / 2 - .9) / 2)]
                    for bx in (.95, 2.9):
                        for i in range(7):
                            an = math.radians(180 - (i + .5) * 180 / 7); c = bx + .675
                            with m.at((c + .8 * math.cos(an), 17.6 + 2.74 + .78 * math.sin(an), .03), roll=math.degrees(an) - 90): m.box((.36, .26, .2), STN, STONE, .03, solid=False)
                    m.box((.3, 3.1, .3), STN, STONE, .05, pos=(2.6, 17.6 + 1.9, .02), solid=False)
                    m.box((1.5, .16, .4), STN, STONE, .04, pos=(1.62, 18.05, .05), solid=False); m.box((1.5, .16, .4), STN, STONE, .04, pos=(3.57, 18.05, .05), solid=False)
                    if side in (0, 3):                         # clock faces, stopped at the hour the valves closed
                        with m.at((W / 2, 12.9, .06), pitch=90, scale=1.25):
                            m.lathe([(0, .1), (.95, .1), (1.0, .04), (1.1, .1), (1.18, .1), (1.2, 0)], CHALK, PLAIN, 28, solid=False)
                            for i in range(12):
                                a = i * math.pi / 6; m.box((.06, .03, .2 if i % 3 == 0 else .12), DARK, PLAIN, .005, pos=(.8 * math.sin(a), .115, .8 * math.cos(a) * -1), solid=False)
                            for an, l, t in ((205, .5, .07), (62, .74, .05)):
                                with m.at((0, .13, 0), yaw=an): m.box((t, .03, l), DARK, PLAIN, .01, pos=(0, 0, -l / 2 + .06), solid=False)
        quoins(m, W, W, 17.1)
        # spire: eight sides, tiled in bands
        s0, sh = W / 2 + .3, 9.0
        cs = [(math.cos(math.radians(22.5 + 45 * i)), math.sin(math.radians(22.5 + 45 * i))) for i in range(9)]
        for i in range(8):
            a, b = cs[i], cs[i + 1]; r0, r1 = s0 * 1.05, .28
            m.tiles((b[0] * r0, 22.2, b[1] * r0), (a[0] * r0, 22.2, a[1] * r0), (a[0] * r1, 22.2 + sh, a[1] * r1), (b[0] * r1, 22.2 + sh, b[1] * r1), SLATE if i % 2 else '#66747d', rng, .42, .5)
            m.quad((b[0] * r0, 22.2, b[1] * r0), (a[0] * r0, 22.2, a[1] * r0), (a[0] * r1, 22.2 + sh, a[1] * r1), (b[0] * r1, 22.2 + sh, b[1] * r1), '#3d4348', WOOD)
        m.quad((-s0, 22.25, s0), (s0, 22.25, s0), (s0, 22.25, -s0), (-s0, 22.25, -s0), WOODD, WOOD, (0, -1, 0))
        with m.at((0, 22.2 + sh, 0)):
            m.lathe([(.3, -.3), (.3, 0), (.12, .15), (.06, .4), (.05, .7), (.24, .9), (.24, 1.1), (.05, 1.3), (.03, 2.4), (0, 2.45)], MUST, METAL, 10, solid=False)
            with m.at((0, 2.05, 0), yaw=28):
                m.box((.9, .05, .05), MUST, METAL, .01, solid=False); m.tris([[(.4, .22, 0), (.4, -.22, 0), (.75, 0, 0)], [(.4, -.22, .01), (.4, .22, .01), (.75, 0, .01)]], [[(0, 0, 1)] * 3, [(0, 0, -1)] * 3], MUST, METAL, solid=False)
                m.grid(lambda u, v: np.stack([-.45 - u * .45, (v - .5) * (.1 + .55 * u), np.sin(u * 5) * .04], -1), 5, 3, MUST, METAL, True, solid=False)
        # belfry floor with a stair well, and the bell frame
        fy = 17.65
        for (a, b, c, d) in ((-1.05, 2.1, -2.1, 1.05), (1.05, 2.1, 1.05, 2.1), (-2.1, -1.05, -2.1, -1.3)): m.box((b - a, .2, d - c), WOODC, WOOD, .02, pos=((a + b) / 2, fy - .1, (c + d) / 2))
        for (a, b, c, d) in ((-1.05, -1.05, -1.25, 1.05), (-1.05, 1.05, 1.05, 1.05)):
            m.box((max(b - a, .07), .07, max(d - c, .07)), WOODD, WOOD, .012, pos=((a + b) / 2, fy + .92, (c + d) / 2)); m.box((max(b - a, .05), .05, max(d - c, .05)), WOODD, WOOD, .01, pos=((a + b) / 2, fy + .5, (c + d) / 2))
            for q in (0, 1): m.box((.08, .95, .08), WOODD, WOOD, .012, pos=(a + (b - a) * q, fy + .47, c + (d - c) * q))
        m.box((4.6, .3, .3), WOODD, WOOD, pos=(0, 21.2, 0))
        # a stone stair winds up the inside: 4 flights a storey
        n = 96
        for i in range(n):
            k, j = divmod(i, 6)
            with m.at((0, (i + 1) * fy / n, 0), yaw=-(k % 4) * 90):
                m.box((.39, .16, 1.0), STN, STONE, .02, pos=(-1.05 + (j + .5) * .35, -.08, -1.55), solid=False)
                if j == 5: m.box((1.0, .16, 1.0), STN2, STONE, .02, pos=(1.55, -.08, -1.55), solid=False)
        # collision as ramps with corner landings
        def ring(t):
            side = int(t + 1e-6) % 4; q = t - int(t + 1e-6)
            R = rot(side * 90); return R, q
        for k in range(16):
            R = rot(-(k % 4) * 90); ya, yb = fy * k / 16, fy * (k + 1) / 16
            pts = [(-2.05, ya, -2.05), (-2.05, ya, -1.05), (-1.05, ya, -1.05), (-1.05, ya, -2.05), (1.05, yb, -2.05), (1.05, yb, -1.05), (2.05, yb, -1.05), (2.05, yb, -2.05)]
            pts = [m.point(R @ np.array(p)) for p in pts]
            m.col.append(np.array([[pts[a] for a in t] for t in ((0, 1, 2), (0, 2, 3), (3, 2, 5), (3, 5, 4), (4, 5, 6), (4, 6, 7))]))
        mark(m, 'finds', 'belfry', (.7, fy + .05, -.9))
        weeds(m, [(q, 17.2, W / 2 + .3) for q in np.linspace(-2.5, 2.5, 12)] + [(W / 2 + .3, 17.2, q) for q in np.linspace(-2.5, 2.5, 12)], rng, 200, (.5, 2.4), .032, hang=True)


def nave(m, x, z, rng):
    L, D, H, base = 15.5, 9.0, 6.6, SQUARE
    with m.at((x, base, z)):
        c0 = len(m.P)
        for sz, yw in ((1, 0), (-1, 180)):
            with m.at((0, 0, 0), yaw=yw):
                with m.at((-L / 2, 0, D / 2)):
                    wi = [(L * (i + .5) / 4 - .6, 1.7, L * (i + .5) / 4 + .6, 5.2, .6) for i in range(4)]
                    m.wall(L, H, wi, .5, CREAM, CHALK)
                    for o in wi:
                        c = (o[0] + o[2]) / 2
                        for i in range(9):
                            an = math.radians(180 - (i + .5) * 20)
                            with m.at((c + .72 * math.cos(an), 4.6 + .72 * math.sin(an), .03), roll=math.degrees(an) - 90): m.box((.27, .22, .2), STN, STONE, .03, solid=False)
                        for s in (-1, 1): m.box((.2, 2.9, .2), STN, STONE, .03, pos=(c + s * .7, 3.15, .02), solid=False)
                        m.box((1.8, .16, .4), STN, STONE, .04, pos=(c, 1.62, .06), solid=False); m.box((.09, 3.4, .1), STN, STONE, .02, pos=(c, 3.4, -.25), solid=False)
                        for q in (2.7, 3.7): m.box((1.2, .07, .08), STN, STONE, .02, pos=(c, q, -.25), solid=False)
                    for i in range(5):
                        with m.at((L * i / 4, 0, .3)): m.box((.6, 4.6, .8), STN2, STONE, .06, pos=(0, 2.3, 0)); m.box((.7, .2, 1.0), STN, STONE, .05, pos=(0, 4.65, 0), solid=False)
        with m.at((0, 0, 0), yaw=90):
            with m.at((-D / 2, 0, L / 2)):
                m.wall(D, H, [(D / 2 - 1, 0, D / 2 + 1, 3.4, 1.0)], .5, CREAM, CHALK)
                if rng.random() < .65:                       # store doors, some of them left open
                    dc = rng.choice(['#5d8790', '#7f9a72', '#b5735a', '#b9a57a'])
                    for i in range(8):
                        if i > 3 and rng.random() < .25: continue
                        m.box((.29, o[3] - rng.uniform(0, .25), .06), np.asarray(rgb(dc)) * rng.uniform(.75, 1.1), WOOD, .012, pos=(o[0] + .16 + i * .305, o[3] / 2 - .1, -.62), solid=False)
                    for y in (.55, 1.75): m.box((2.4, .16, .05), WOODD, WOOD, .01, pos=(c, y, -.56), solid=False)
                for i in range(9):
                    an = math.radians(180 - (i + .5) * 20)
                    with m.at((D / 2 + 1.15 * math.cos(an), 2.4 + 1.15 * math.sin(an), .04), roll=math.degrees(an) - 90): m.box((.42, .3, .26), STN if i != 4 else CHALK, STONE, .03, solid=False)
                for s in (-1, 1): m.box((.3, 2.4, .26), STN, STONE, .03, pos=(D / 2 + s * 1.15, 1.2, .04), solid=False)
                with m.at((D / 2, 5.3, .05), pitch=90): m.lathe([(0, 0), (.62, 0), (.62, .08), (.85, .1), (.88, 0)], STN, STONE, 20, solid=False); m.lathe([(.6, .03), (0, .03)], '#26363c', GLASS, 20, solid=False)
        rise = D / 2 * math.tan(math.radians(34))
        m.tris([[(L / 2, H, -D / 2), (L / 2, H, D / 2), (L / 2, H + rise, 0)]], [[(1, 0, 0)] * 3], CREAM, PLASTER); m.tris([[(L / 2 - .5, H, D / 2), (L / 2 - .5, H, -D / 2), (L / 2 - .5, H + rise, 0)]], [[(-1, 0, 0)] * 3], CHALK, PLASTER)
        # the south slope has fallen in: light falls on the pews
        for sz, hs in ((1, [(.42, .5, .2), (.6, .62, .17), (.52, .3, .1)]), (-1, [])):
            a, b, c, e = (-L / 2, H - .4, sz * (D / 2 + .6)), (L / 2 + .4, H - .4, sz * (D / 2 + .6)), (L / 2 + .4, H + rise + .05, 0), (-L / 2, H + rise + .05, 0)
            if sz < 0: a, b, c, e = b, a, e, c
            m.tiles(a, b, c, e, TERRA2, rng, .34, .46, holes=hs)
            if not hs: m.quad(a, b, c, e, np.asarray(rgb(TERRA2)) * .7, WOOD); m.quad(b, a, e, c, WOODC, WOOD)
        for i in range(8):
            x0 = -L / 2 + .6 + i * L / 7.4
            for sz in (-1, 1):
                p0, p1 = np.array((x0, H - .2, sz * D / 2)), np.array((x0, H + rise - .1, 0))
                with m.at((p0 + p1) / 2, pitch=34 * sz): m.box((.2, .26, np.linalg.norm(p1 - p0)), WOODD, WOOD, .02, solid=False)
            m.box((.2, .26, D), WOODD, WOOD, .02, pos=(x0, H + .1, 0), solid=False)
        m.quad((-L / 2, .04, D / 2), (L / 2, .04, D / 2), (L / 2, .04, -D / 2), (-L / 2, .04, -D / 2), '#a89c86', COBBLE, (0, 1, 0))
        for i in range(5):
            for s in (-1, 1):
                if (i, s) == (2, 1): continue
                with m.at((L / 2 - 4.6 - i * 1.5, 0, s * 2.35), yaw=-90 + rng.normal(0, 3)): furniture(m, 'bench', rng); 
        with m.at((-L / 2 + 1.6, 0, 0)):
            m.box((2.4, .2, 5), STN, STONE, .04, pos=(0, .1, 0)); m.box((.9, 1.0, 2.2), CHALK, STONE, .05, pos=(-.2, .7, 0)); m.box((1.1, .12, 2.5), STN, STONE, .04, pos=(-.2, 1.25, 0))
        mark(m, 'finds', 'church', (-L / 2 + 1.4, 1.33, .4)); mark(m, 'rooms', 'church', (0, 0, 0))


def civic():
    m = Mesh(); rng = np.random.default_rng(11)
    tower(m, -9.6, -17.2, rng)
    nave(m, 1.2, -17.6, rng)
    return m


def walls():
    m = Mesh(); rng = np.random.default_rng(5)
    retaining(m, -36, 45, -22.9, SQUARE, UPPER, rng, gaps=[(12.0, 16.4)], arches=False)
    retaining(m, -36, 45, 17.1, LOWER, SQUARE, rng, gaps=[(12.2, 16.2)], arches=True)
    for i in range(65):                                      # flagstones over the arches
        for j in range(2): m.box((1.235, .16, 1.13), np.asarray(rgb(STN2)) * rng.uniform(.84, 1.08), STONE, .02, pos=(-36 + (i + .5) * 81 / 65, SQUARE - .055 + rng.normal(0, .004), 14.98 + .57 + j * 1.145))
    retaining(m, -36, 45, 36.1, QUAY, LOWER, rng, gaps=[(12.2, 16.2)])
    # side walls of the Long Hill, wherever it stands off the terrace beside it
    zs = np.arange(-37, 50, 2.0)
    for z in zs:
        r, t = float(height(-37, z + 1)), float(terrace(z + 1)); lo, hi = min(r, t), max(r, t)
        if hi - lo < .5: continue
        m.box((1.1, hi - lo + 1.3 + .8, 2.0), STN, ASHLAR, .01, pos=(-35.55, (lo + hi + .8 - 1.3) / 2, z + 1)); m.box((1.25, .16, 2.02), STN, STONE, .05, pos=(-35.55, hi + .88, z + 1), solid=False)
    z = steps(m, 14.2, -23.6, UPPER, SQUARE, 4.0, rng); z = steps(m, 14.2, 16.2, SQUARE, LOWER, 3.8, rng); steps(m, 14.2, 35.2, LOWER, QUAY, 3.8, rng)
    # an arch over the head of the great stair
    with m.at((11.6, UPPER, -25.2)):
        m.wall(5.2, 5.6, [(.6, 0, 4.6, 4.4, 1.7)], 1.2, ROSE, CHALK); m.box((5.7, .24, 1.6), STN, STONE, .05, pos=(2.6, 5.7, -.6))
        for i in range(11):
            an = math.radians(180 - (i + .5) * 180 / 11)
            with m.at((2.6 + 2.15 * math.cos(an), 2.7 + 1.85 * math.sin(an), .03), roll=math.degrees(an) - 90): m.box((.62, .36, .24), STN if i != 5 else CHALK, STONE, .04, solid=False)
    # the bridge over the old river
    with m.at((-41, QUAY, 57), yaw=90):
        L = 22
        m.wall(L, 3.6, [(2.5, 0, 9.8, 2.9, 2.7), (12.2, 0, 19.5, 2.9, 2.7)], 5.4, STN2, STN2, STONE, STONE) if False else None
        for s in (-1, 1):
            with m.at((-L / 2, -3.6, s * 2.6)):
                with m.at((0, 0, 0) if s > 0 else (L, 0, 0), yaw=0 if s > 0 else 180): m.wall(L, 4.4, [(1.5, 0, 9.6, 3.3, 3.1), (12.4, 0, 20.5, 3.3, 3.1)], .6, STN, STN2, ASHLAR, STONE)
        m.box((L, .5, 5.2), STN2, STONE, .05, pos=(0, -.25 + .12, 0)); m.box((1.6, 3.4, 5.2), STN2, STONE, .05, pos=(0, -2, 0))
        for i in range(15):
            for s in (-1, 1): m.box((L / 15 - .03, .2, .72), STN, STONE, .05, pos=(-L / 2 + (i + .5) * L / 15, .9, s * 2.35), solid=False)
    return m


def houses(which):
    m = Mesh()
    U, Q, Lw, K = UPPER, SQUARE, LOWER, QUAY
    a = dict(
        upper=[
            dict(x=-30, z=-51, base=U, w=8, d=7, n=2, yaw=0, wall=OCHRE, shut=GREEN, seed=1, door=.3),
            dict(x=-20.6, z=-52, base=U, w=9, d=8, n=2, yaw=0, wall=CHALK, shut=BLUE, seed=2, door=.75, inside='school', roof=TERRA2, holes=[(.7, .55, .13, 1)]),
            dict(x=-11, z=-51, base=U, w=7.4, d=7, n=2, yaw=0, wall=ROSE, shut=SAGE, seed=3, door=.3, balcony=True, ridge='z'),
            dict(x=-1.5, z=-52, base=U, w=9.4, d=8, n=2, yaw=0, wall=SAGE, shut=PLUM, seed=4, door=.5),
            dict(x=8.6, z=-51, base=U, w=8, d=7, n=2, yaw=0, wall=CREAM, shut=GREEN, seed=5, door=.7, roof=TERRA2),
            dict(x=22, z=-51.5, base=U, w=10, d=7.6, n=2, yaw=0, wall=OCHRE, shut=BLUE, seed=6, door=.3, balcony=True),
            dict(x=33, z=-51, base=U, w=8, d=7, n=2, yaw=0, wall=ROSE, shut=GREEN, seed=7, door=.6, ridge='z', holes=[(.4, .5, .22, 1)]),
        ],
        middle=[
            dict(x=-29.5, z=-31, base=U, w=8.4, d=8, n=2, yaw=180, wall=CREAM, shut=PLUM, seed=8, door=.5),
            dict(x=-20, z=-30.6, base=U, w=7.6, d=8, n=2, yaw=180, wall=SKY, shut=CHALK, seed=9, door=.4, ridge='z', roof=TERRA2),
            dict(x=-10, z=-31, base=U, w=9.6, d=7.6, n=2, yaw=180, wall=ROSE, shut=GREEN, seed=10, door=.6),
            dict(x=.6, z=-30.6, base=U, w=8.6, d=7.6, n=2, yaw=180, wall=CHALK, shut=MUST, seed=12, door=.4),
            dict(x=24, z=-31, base=U, w=10.4, d=8, n=2, yaw=180, wall=OCHRE, shut=GREEN, seed=13, door=.5),
            dict(x=35.4, z=-31, base=U, w=8.6, d=8, n=2, yaw=180, wall=CREAM, shut=BLUE, seed=14, door=.5, ridge='z', holes=[(.5, .55, .2, -1)]),
        ],
        square=[
            dict(x=36.5, z=-14.5, base=Q, w=9.6, d=8, n=3, yaw=-90, wall=ROSE, shut=GREEN, seed=20, door=.35, balcony=True),
            dict(x=36.5, z=-3.6, base=Q, w=9, d=8, n=2, yaw=-90, wall=CHALK, shut=MUST, seed=21, door=.62, inside='bakery', sign=sign_bread, holes=[(.35, .55, .16, 1)]),
            dict(x=36.5, z=7.4, base=Q, w=9.6, d=8, n=3, yaw=-90, wall=SKY, shut=PLUM, seed=22, door=.4, ridge='z', roof=TERRA2),
            dict(x=-26.5, z=-15, base=Q, w=9, d=8.4, n=3, yaw=0, wall=OCHRE, shut=BLUE, seed=23, door=.5, balcony=True),
        ],
        lower=[
            dict(x=-29, z=31.2, base=Lw, w=9, d=7, n=1, yaw=180, wall=ROSE, shut=GREEN, seed=30, door=.4),
            dict(x=-18.8, z=31.2, base=Lw, w=9, d=7, n=2, yaw=180, wall=CREAM, shut=BLUE, seed=31, door=.38, inside='blue', door_color=BLUE, holes=[(.6, .5, .14, 1)]),
            dict(x=-8.5, z=31.2, base=Lw, w=8.6, d=7, n=1, yaw=180, wall=OCHRE, shut=PLUM, seed=32, door=.6, holes=[(.5, .5, .24, -1)]),
            dict(x=2.4, z=31.2, base=Lw, w=9.6, d=7, n=2, yaw=180, wall=SAGE, shut=CHALK, seed=33, door=.4, inside='apothecary', sign=sign_mortar, roof=TERRA2),
            dict(x=24, z=31.2, base=Lw, w=10, d=7, n=2, yaw=180, wall=CHALK, shut=GREEN, seed=34, door=.5),
            dict(x=35.4, z=31.2, base=Lw, w=9, d=7, n=1, yaw=180, wall=ROSE, shut=BLUE, seed=35, door=.5, ridge='z'),
        ],
        west=[
            dict(x=-51.5, z=-44, base=float(hill(-44)) + .3, w=9, d=8, n=2, yaw=90, wall=CHALK, shut=GREEN, seed=40, door=.5),
            dict(x=-51.5, z=-33.5, base=float(hill(-33.5)) + .2, w=8.4, d=8, n=2, yaw=90, wall=ROSE, shut=BLUE, seed=41, door=.6, ridge='z'),
            dict(x=-51.5, z=-11.6, base=float(hill(-11.6)) + .2, w=8.6, d=8, n=2, yaw=90, wall=SAGE, shut=CHALK, seed=43, door=.5, balcony=True),
            dict(x=-51.5, z=0, base=float(hill(0)) + .2, w=9.4, d=8, n=3, yaw=90, wall=CREAM, shut=GREEN, seed=44, door=.4, roof=TERRA2),
            dict(x=-51.5, z=11.4, base=float(hill(11.4)) + .2, w=8.4, d=8, n=2, yaw=90, wall=SKY, shut=MUST, seed=45, door=.5, ridge='z'),
            dict(x=-51.5, z=22.4, base=float(hill(22.4)) + .2, w=9, d=8, n=2, yaw=90, wall=ROSE, shut=GREEN, seed=46, door=.5),
            dict(x=-51.5, z=33.4, base=float(hill(33.4)) + .2, w=8.6, d=8, n=2, yaw=90, wall=OCHRE, shut=BLUE, seed=47, door=.6, holes=[(.4, .5, .22, 1)]),
        ],
        quay=[dict(x=31, z=43.4, base=K, w=9, d=8, n=3, yaw=-90, wall=CREAM, shut=GREEN, seed=50, door=.5, inside='mill', roof=TERRA2)],
    )[which]
    for h in a: house(m, **h)
    if which == 'quay':
        with m.at((31, K + 1.9, 48.6)):                 # the wheel
            for s in (-.7, .7):
                m.tube([(3.3 * math.cos(t), 3.3 * math.sin(t), s) for t in np.linspace(0, 2 * math.pi, 33)], .12, WOODC, WOOD, 6)
                for i in range(6): m.tube([(0, 0, s), (3.3 * math.cos(i * math.pi / 3), 3.3 * math.sin(i * math.pi / 3), s)], .09, WOODC, WOOD, 6)
            for i in range(20):
                with m.at((3.15 * math.cos(i * math.pi / 10), 3.15 * math.sin(i * math.pi / 10), 0), roll=i * 18): m.box((.7, .06, 1.5), WOODL, WOOD, .015)
            m.tube([(0, 0, -1.6), (0, 0, 1.2)], .2, WOODD, WOOD, 8)
    return m


def props():
    m = Mesh(); rng = np.random.default_rng(21)
    dead_tree(m, -19, SQUARE, 3.5, 1.55, 4)
    for q in range(8):                                   # a round bench under it
        with m.at((-19, SQUARE, 3.5), yaw=q * 45): m.box((1.5, .08, .5), WOODL, WOOD, pos=(0, .46, 2.15)); m.box((.14, .44, .4), STN, STONE, pos=(.6, .22, 2.15))
    bandstand(m, 19.5, SQUARE, 3.6, rng)
    dead_tree(m, -51, float(hill(-22.6)) + .1, -22.6, 1.2, 9)      # a gap in the west row, so the low sun gets into the hill
    def wedge(r0, r1, a, da, c, y=0.0):                   # a slab cut to fit a round
        j = len(m.P); m.box((r1 - r0, .09, 1.0), np.asarray(rgb(c)) * rng.uniform(.82, 1.08), STONE, .02, pos=((r0 + r1) / 2, 0, 0), solid=False)
        def bend(p):
            r = p[:, 0]; t = a + p[:, 2] * (da - .03 / np.maximum(r, .3)); return np.stack([2 + r * np.cos(t), SQUARE - .018 + y + p[:, 1], 1 + r * np.sin(t)], 1)
        m.warp(bend, j)
    for r0, r1, k, c in ((.05, .7, 4, STN), (.73, 1.7, 8, CREAM), (1.73, 2.1, 16, STN2), (4.3, 4.85, 32, STN), (4.88, 5.2, 48, CREAM), (9.1, 9.65, 64, STN)):   # paving round where the boat comes down
        for i in range(k): wedge(r0, r1, (i + .5) * 2 * math.pi / k, 2 * math.pi / k, c, rng.normal(0, .002))
    for i in range(16):                                      # spokes
        for j in range(3): wedge(2.13 + j * .72, 2.82 + j * .72, i * math.pi / 8, .16 + .012 * (i % 2), [CREAM, '#b9887a'][i % 2])
    for sx in (-1, 1):                                       # the cradle the ferry comes down in
        for z in (-.1, 2.1):
            m.box((.95, .1, .24), WOODD, WOOD, .015, pos=(2 + sx * .85, SQUARE + .07, z), solid=False); m.box((.16, .24, .2), WOODC, WOOD, .015, pos=(2 + sx * .92, SQUARE + .2, z), solid=False)
            with m.at((2 + sx * .82, SQUARE + .30, z), roll=sx * 50): m.box((.42, .07, .34), WOODL, WOOD, .015, solid=False)
    with m.at((22, LOWER, 23)):                              # the well
        m.lathe([(1.25, 0), (1.25, .2), (1.1, .22), (1.1, .85), (1.2, .88), (1.2, 1.02), (.8, 1.02), (.8, 0)], STN, STONE, 18)
        m.lathe([(.8, .3), (0, .3)], '#1d3a40', GLASS, 18, solid=False)
        for s in (-1, 1): m.box((.16, 2.6, .16), WOODC, WOOD, pos=(s * 1.0, 1.3, 0))
        m.tube([(-1.05, 2.1, 0), (1.25, 2.1, 0)], .09, WOODD, WOOD, 8, solid=False)
        for sz in (-1, 1):
            a, b, c, e = (-1.5, 2.45, sz * .95), (1.5, 2.45, sz * .95), (1.5, 3.1, 0), (-1.5, 3.1, 0)
            if sz < 0: a, b, c, e = b, a, e, c
            m.tiles(a, b, c, e, TERRA, rng, .26, .36); m.quad(b, a, e, c, WOODD, WOOD)
    for i, (x, z) in enumerate([(-32, 13.2), (-6, 13.2), (8, 13.2), (30, 13.2), (30, -20), (-14, -8.5), (-33, -9)]): lamp_post(m, x, SQUARE, z, i)
    for i, (x, z) in enumerate([(-34, -38.2), (-14, -45.2), (5, -38.2), (28, -45.2), (42, -38.2)]): lamp_post(m, x, UPPER, z, i + 9)
    for i, (x, z) in enumerate([(-33, 19.4), (-13, 26.6), (8.6, 19.4), (30, 26.6)]): lamp_post(m, x, LOWER, z, i + 3)
    for i, (x, z) in enumerate([(-30, 37.8), (-8, 49), (20, 37.8)]): lamp_post(m, x, QUAY, z, i + 5)
    def stall(x, y, z, yaw, c):
        with m.at((x, y, z), yaw=yaw):
            for sx in (-1.2, 1.2):
                m.box((.09, 2.4, .09), WOODC, WOOD, .015, pos=(sx, 1.2, -.7)); m.box((.09, 2.05, .09), WOODC, WOOD, .015, pos=(sx, 1.02, .7))
            m.box((2.6, .08, 1.3), WOODL, WOOD, pos=(0, .85, 0)); m.box((2.6, .3, .04), WOODC, WOOD, pos=(0, .7, .66))
            for i in range(8): m.grid(lambda u, v, i=i: np.stack([-1.45 + (i + u) * .3625, 2.42 - v * .42 - .12 * np.sin(v * 3.1), -.85 + v * 1.9], -1), 1, 5, [c, CHALK][i % 2], CLOTH, True, solid=False)
    stall(22, SQUARE, -8, 6, GREEN); stall(26.4, SQUARE, -8.4, -8, MUST); stall(-28, SQUARE, 9, 176, PLUM)
    def scatter(kind, spots, y):
        for (x, z, yw) in spots:
            with m.at((x, y, z), yaw=yw): furniture(m, kind, rng)
    scatter('barrel', [(31.6, -8.6, 0), (30.9, -9.2, 30), (-30.6, -10, 0), (7.6, -11.6, 0)], SQUARE); scatter('crate', [(24.6, -9.6, 12), (24.2, -7.0, 50), (-26, 9.6, 8)], SQUARE)
    scatter('bench', [(-8, 14.4, 180), (3, 14.4, 180), (26, 14.4, 178)], SQUARE); scatter('bench', [(-24, -47, 0), (14, -47, 4)], UPPER); scatter('barrel', [(6.4, -47.2, 0), (-35, -47.6, 0), (27.6, -47.1, 0)], UPPER)
    scatter('crate', [(-23.6, 27, 5), (-4, 27.0, 40), (18, 19.0, 10)], LOWER); scatter('barrel', [(-24.4, 26.8, 0), (8, 27.1, 0), (30.2, 27, 0)], LOWER)
    scatter('crate', [(-14, 47, 5), (-13.2, 47.6, 40), (-13.7, 46.1, 15), (12, 48, 10)], QUAY); scatter('barrel', [(-16, 47.4, 0), (-15.3, 47.9, 0), (-20, 38, 0), (24, 39, 0)], QUAY)
    with m.at((-13.7, QUAY + .63, 47.0), yaw=20): furniture(m, 'crate', rng)
    # hand cart
    with m.at((-2, SQUARE + .1, 6.5), yaw=35, pitch=6):
        m.box((1.3, .08, 2.1), WOODL, WOOD, pos=(0, .7, 0))
        for s in (-1, 1):
            m.box((.06, .35, 2.1), WOODC, WOOD, pos=(s * .65, .9, 0)); m.box((.07, .07, 1.2), WOODC, WOOD, pos=(s * .5, .7, 1.6))
            with m.at((s * .8, .5, -.2), roll=90):
                m.lathe([(.5, -.04), (.56, -.04), (.56, .04), (.5, .04), (.5, -.04)], WOODD, WOOD, 18, solid=False); m.lathe([(0, -.08), (.09, -.08), (.09, .08), (0, .08)], WOODD, WOOD, 8, solid=False)
                for i in range(4):
                    with m.at((0, 0, 0), yaw=i * 45): m.box((1.04, .05, .06), WOODC, WOOD, .01, solid=False)
    # drowned boats on the quay side, a crane, mooring posts
    for (x, y, z, yw, rl, c) in ((-26, QUAY + .1, 45, 62, 24, BLUE), (4, RIVER + .2, 56.5, 100, -14, ROSE), (17, RIVER + .1, 58.5, 74, 20, SAGE), (-62, float(height(-62, 62)) + .2, 62, 30, 18, OCHRE)):
        with m.at((x, y, z), yaw=yw, roll=rl): hull(m, 5.2, 1.7, .75, c, rng)
    for x in np.arange(-32, 44, 6.4): m.lathe([(0, 0)], WOODC) if False else None
    for x in np.arange(-32, 27, 5.9):
        with m.at((x, QUAY - 3, 50.2), roll=rng.normal(0, 2)): m.lathe([(.2, 0), (.19, 3.9), (.12, 4.0), (0, 4.0)], WOODD, WOOD, 8)
    m.wallq = None
    retaining(m, -36, 45, 51.0, RIVER - .6, QUAY, rng, parapet=False)
    with m.at((-4, QUAY, 44), yaw=20):
        m.box((1.6, .5, 1.6), STN2, STONE, pos=(0, .25, 0)); m.box((.34, 4.6, .34), WOODD, WOOD, pos=(0, 2.6, 0))
        with m.at((0, 4.6, 0), pitch=-24): m.box((.26, .26, 5.2), WOODC, WOOD, pos=(0, .1, 1.7))
        m.tube([(0, 6.35, 4.0), (0, 3.0, 4.0)], .025, '#4b4438', PLAIN, 5, solid=False); m.tube([(0, 5.0, -.7), (0, 3.4, -.05)], .07, WOODD, WOOD, 6, solid=False)
        with m.at((0, 2.4, 4.0), yaw=30): furniture(m, 'crate', rng)
    # washing lines across the lower street, still up
    for (x, z0, z1) in ((-14, 17.4, 27.4), (-24.4, 17.4, 27.6), (20.2, 17.4, 27.4)):
        z0, z1 = z0 + 1.1, z1 - .9
        for z in (z0, z1): m.box((.12, 4.9, .12), WOODD, WOOD, .015, pos=(x, LOWER + 2.45, z)); m.box((.5, .08, .08), WOODD, WOOD, .01, pos=(x, LOWER + 4.4, z), solid=False); m.box((.5, .4, .5), STN, STONE, .05, pos=(x, LOWER + .15, z))
        q = np.linspace(0, 1, 12); pts = np.stack([np.full(12, x), LOWER + 4.4 - 1.0 * np.sin(q * np.pi) * .6, z0 + (z1 - z0) * q], 1)
        m.tube(pts, .012, '#5b5348', PLAIN, 4, solid=False)
        for i, c in zip((2, 4, 5, 7, 9), rng.permutation([CHALK, ROSE, SKY, MUST, CREAM])):
            p = pts[i]; w = rng.uniform(.5, .9); h = rng.uniform(.6, 1.1)
            m.grid(lambda u, v: np.stack([p[0] + (.10 * np.sin(u * 8 + v * 2 + i) + .12 * v) * v, p[1] - v * h + .035 * np.sin(u * 9 + i) * v, p[2] + (u - .5) * w * (1 - .10 * np.sin(v * 3))], -1), 9, 7, c, CLOTH, True, sway=lambda u, v: v * .6, solid=False)
    return m


def hull(m, L, B, H, color, rng, trim=WOODL):
    """An open clinker boat, bow towards +z."""
    def sec(u, v, o=0.0):
        s = u * 2 - 1
        beam = (B / 2 - o) * np.power(np.clip(1 - np.abs(s) ** 2.4 * np.where(s > 0, 1, .55), 0, 1), .75)
        th = (v - .5) * 2
        x = beam * np.sign(th) * np.abs(th) ** .75
        keel = .16 * np.abs(s) ** 2 * H; sheer = H * (1 + .38 * np.abs(s) ** 2.5 * np.where(s > 0, 1.2, .6))
        y = keel + o + (sheer - keel - o) * np.abs(th) ** 2.3
        return np.stack([x, y, s * (L / 2 - o)], -1)
    m.grid(lambda u, v: sec(u, v), 20, 14, color, WOOD)
    m.grid(lambda u, v: sec(u, 1 - v, .05), 20, 14, lambda V: rgb(WOODL) * (.80 + .34 * ((np.floor(V[..., 1:2] / .1) * .381) % 1)), WOOD)
    for i, s in ((-2, 1), (-1, -1)):                 # planking faces out, lining faces in
        c = m.point((0, H * .9, 0)); R = m.stack[-1][0]; q = (m.P[i] - c) @ R * (1, 1, .05)
        m.N[i] = m.N[i] * np.sign(((m.N[i] @ R) * q).sum(-1, keepdims=True) + 1e-9) * s
    for v in (0.0, 1.0):
        u = np.linspace(0, 1, 21); p = sec(u, np.full(21, v)); m.tube(p, .05, trim, WOOD, 6, solid=False)
    e = sec(np.zeros(17), np.linspace(0, 1, 17)); e[:, 1] = np.minimum(e[:, 1], H * 1.03); w = [q for q in e if q[1] < H * 1.02]        # the stern board
    for dz, c, s in ((0, color, -1), (.05, WOODL, 1)):
        for a, b in zip(e, e[1:]): m.tris([[a + (0, 0, dz), b + (0, 0, dz), (0, H * 1.03, e[0][2] + dz)]], [[(0, 0, s)] * 3], c, WOOD, solid=False)
    m.box((e[:, 0].max() * 2, .06, .11), trim, WOOD, .015, pos=(0, H * 1.04, e[0][2] + .025), solid=False)
    for (v0) in (.1, .2, .8, .9):
        u = np.linspace(.02, .98, 21); p = sec(u, np.full(21, v0), -.01); m.tube(p, .022, color, WOOD, 5, solid=False)
    for z, y in ((-L * .27, .62), (L * .06, .62), (L * .3, .72)):
        hw = B / 2 * (1 - abs(2 * z / L) ** 2.4) ** .75
        m.box((hw * 1.75, .05, .28), trim, WOOD, .015, pos=(0, H * y, z))
    for i in range(7):
        z = -L * .36 + i * L * .115; s = 2 * z / L; hw = (B / 2 - .06) * (1 - abs(s) ** 2.4 * (1 if s > 0 else .55)) ** .75
        a = np.linspace(-1, 1, 9)
        m.tube([(hw * np.sign(q) * abs(q) ** .75, .06 + .1 * s * s * H + (H * .97) * abs(q) ** 2.3, z) for q in a], .025, WOODC, WOOD, 5, solid=False)


def shore():
    """The home shore (north) with the boathouse, the far shore (south), the dam."""
    m = Mesh(); rng = np.random.default_rng(31)
    m.solid = False
    gold, olive, rust = ['#d9a441', '#c98a35', '#e0b75a'], ['#7f8c45', '#94994e', '#6a7b45'], ['#b9623a', '#c9793f', '#a5553a']
    rows = lambda v: (v * .618) % 1                       # field walls, in step with fields() in the shader
    for v in range(-2, 14):
        for t in np.arange(-420, 420, 4.4):
            for along in (True, False):
                if along: u, w = t / 44, v
                else: u, w = round(t / 4.4) - rows(v), v + (rng.random() if abs(t) < 90 else 9)
                if w > v + 1: continue
                a, b = u * 44, (w + 6) * 30; x, z = a * .93 - b * .37, b * .93 + a * .37
                if not (-330 < x < 320 and 216 < z < 340) or rng.random() < .16 or height(x, z) < 1.4: continue
                s = rng.uniform(.8, 1.7); m.ball(1.0, rgb(rng.choice(['#66763c', '#7a7f42', '#8f7a3a', '#5b6b3c'])) * rng.uniform(.8, 1.1), WEED, (x, float(height(x, z)) + .5 * s, z), .8, 7, 5, solid=False)
                j = len(m.P) - 1; o = np.array((x, float(height(x, z)), z)); m.P[j] = o + (m.P[j] - o) * (s * 1.5, s, s * 1.5)
    for i in range(2300):
        side = rng.random()
        if side < .42: x, z = rng.uniform(-260, 260), rng.uniform(-150, -84)
        else: x, z = rng.uniform(-360, 330), rng.uniform(215, 345)
        y = float(height(x, z))
        if y < 1.2 or (abs(x) < 13 and -130 < z < -80): continue
        if fbm(np.array([[x * .03, 1, z * .03]]))[0] < (.60 if z > 0 else .53): continue
        far = z > 0
        cols = [gold, olive, olive, rust][int(rng.integers(4))]
        leaf_tree(m, x, y - .2, z, rng.uniform(.9, 1.7) * (1.6 if far else 1), i, cols, tall=rng.random() < .22, blobs=5 if far else 11)
    m.solid = True
    # far cottages; five of them are the people you write to
    homes = []
    for i in range(17):
        x = -190 + i * 25 + rng.uniform(-7, 7); z = 232 + rng.uniform(-4, 22); y = float(height(x, z))
        with m.at((x, y, z), yaw=180 + rng.uniform(-20, 20), scale=1.5):
            m.box((6, 3, 4.6), [CHALK, CREAM, ROSE, OCHRE][i % 4], PLASTER, .04, pos=(0, 1.4, 0), solid=False)
            for sz in (-1, 1): m.quad(*(((-3.3, 2.75, sz * 2.7), (3.3, 2.75, sz * 2.7), (3.3, 4.6, 0), (-3.3, 4.6, 0)) if sz > 0 else ((3.3, 2.75, -2.7), (-3.3, 2.75, -2.7), (-3.3, 4.6, 0), (3.3, 4.6, 0))), TERRA2, TILE, solid=False)
            for sx in (-1, 1): m.tris([[(sx * 3, 2.8, -2.3), (sx * 3, 2.8, 2.3), (sx * 3, 4.4, 0)]], [[(sx, 0, 0)] * 3], CREAM, PLASTER, solid=False)
            m.box((.6, 1.6, .6), STN, STONE, pos=(1.6, 4.4, 0), solid=False)
            for q in (-1.6, 1.6): m.box((.9, 1.1, .06), '#2b3336', GLASS, .01, pos=(q, 1.6, 2.32), solid=False); homes.append([*map(float, m.point((q, 1.6, 2.4)))])
    MARKS['homes'] = homes
    # the dam: a curved wall, buttresses and a walkway, far enough to be a presence
    P = lambda t, y, o=0: np.stack([np.asarray(300 + 46 * np.cos(np.radians(t)) - 46 + o + y * 0), np.asarray(y, float) + 0 * t, 58 + np.asarray(t) * 3.9], -1)
    m.grid(lambda u, v: P(-48 + u * 96, -40 + v * 47, -(1 - v) * 12), 48, 8, '#c9bfaa', ASHLAR, solid=False)
    m.N[-1] = np.where((m.N[-1][..., :1] > 0), -m.N[-1], m.N[-1])
    m.grid(lambda u, v: P(-48 + u * 96, 7 + v * 0, v * 7), 48, 1, '#cfc8b6', STONE, solid=False); m.N[-1][:] = (0, 1, 0)
    for i in range(25):
        t = -48 + i * 4.0; p = P(np.array(t), np.array(0.0))
        m.box((3.4, 50, 2.6), '#a59e8f', STONE, .3, pos=(p[0] - 3.5, -16, p[2]), solid=False, taper=.75)
        m.box((4.6, 1.0, 3.6), '#cfc8b6', STONE, .2, pos=(p[0] - 2, 9.0, p[2]), solid=False)
    for t in (-14, 0, 14):
        p = P(np.array(t), np.array(0.0))
        m.box((9, 13, 11), '#c9c2b2', STONE, .5, pos=(p[0], 13, p[2]), solid=False); m.box((11, 1.4, 13), SLATE, STONE, .3, pos=(p[0], 20, p[2]), solid=False)
        m.box((.6, 5, 6), '#33211f', GLASS, .1, pos=(p[0] - 4.6, 14, p[2]), solid=False)
        MARKS.setdefault('dam', []).append([float(p[0]) - 6.0, 16.0, float(p[2])])
    MARKS['spill'] = [[float(q[0]) - 5, float(q[2])] for q in (P(np.array(float(t)), np.array(0.0)) for t in (-7, 7))]
    return m


def boathouse():
    """Home: a timber boathouse on the north shore with a jetty."""
    m = Mesh(); rng = np.random.default_rng(41)
    z0 = -92.0
    with m.at((0, 1.15, z0)):
        W, D, H = 8.0, 7.0, 3.1
        for i in range(int(W / .25)):
            z = -D / 2; cut = rng.uniform(1.2, 3.4)
            while z < D / 2 - .05:
                e = min(D / 2, z + cut); e = D / 2 if D / 2 - e < .7 else e
                m.box((.246, .08, e - z - .004), np.asarray(rgb(['#c99a63', '#b9824f', '#d6ad78', '#a87447'][rng.integers(4)])) * rng.uniform(.85, 1.1), WOOD, .014, pos=(-W / 2 + .125 + i * .25, -.04, (z + e) / 2), solid=False)
                z = e; cut = rng.uniform(1.8, 3.4)
        m.quad((-W / 2, -.02, D / 2), (W / 2, -.02, D / 2), (W / 2, -.02, -D / 2), (-W / 2, -.02, -D / 2), WOODC, WOOD, (0, 1, 0))
        def planks(L, h, holes, color):
            n = round(L / .22)
            for i in range(n):
                x = (i + .5) * L / n; cuts = sorted([(o[1], o[3]) for o in holes if o[0] < x < o[2]]); y = 0
                for a, b in cuts + [(h, h)]:
                    if a - y > .05: m.box((L / n, a - y, .06), np.asarray(rgb(color)) * rng.uniform(.82, 1.12), WOOD, .012, pos=(x, (a + y) / 2, -.03), solid=True)
                    y = b
        side = [(1.2, .95, 2.9, 2.25), (4.1, .95, 5.8, 2.25)]
        for yw, off, L, holes in ((180, D / 2, W, []), (90, W / 2, D, side), (-90, W / 2, D, side)):
            with m.at((0, 0, 0), yaw=yw):
                with m.at((-L / 2, 0, off)):
                    planks(L, H, holes, '#4f8a94')
                    for o in holes:
                        for a, b, c, d in ((o[0] - .06, o[1], .12, o[3] - o[1]), (o[2] + .06, o[1], .12, o[3] - o[1])): m.box((c, d + .2, .14), CHALK, WOOD, .015, pos=(a, b + d / 2, -.02), solid=False)
                        for y in (o[1] - .05, o[3] + .05): m.box((o[2] - o[0] + .3, .12, .16), CHALK, WOOD, .015, pos=((o[0] + o[2]) / 2, y, 0), solid=False)
                        m.box((.05, o[3] - o[1], .05), CHALK, WOOD, .01, pos=((o[0] + o[2]) / 2, (o[1] + o[3]) / 2, -.03), solid=False); m.box((o[2] - o[0], .05, .05), CHALK, WOOD, .01, pos=((o[0] + o[2]) / 2, (o[1] + o[3]) / 2, -.03), solid=False)
        for sx in (-1, 1):
            for sz in (-1, 1): m.box((.2, H + .1, .2), CHALK, WOOD, .02, pos=(sx * W / 2, H / 2, sz * D / 2))
        m.box((W, .26, .2), CHALK, WOOD, pos=(0, H, D / 2)); m.box((W, .2, .2), CHALK, WOOD, pos=(0, H, -D / 2))
        rise = 2.0
        for sx in (-1, 1):
            a, b, c, e = (sx * (W / 2 + .55), H - .22, D / 2 + .8), (sx * (W / 2 + .55), H - .22, -D / 2 - .4), (0, H + rise, -D / 2 - .4), (0, H + rise, D / 2 + .8)
            if sx < 0: a, b, c, e = b, a, e, c
            m.tiles(a, b, c, e, TERRA, rng, .3, .42); m.quad(a, b, c, e, WOODD, WOOD); m.quad(*(np.array(q) - (0, .1, 0) for q in (b, a, e, c)), WOODC, WOOD, solid=False)
        m.tube([(0, H + rise + .05, D / 2 + .8), (0, H + rise + .05, -D / 2 - .4)], .13, TERRA, TILE, 8, solid=False)
        for z in (D / 2, -D / 2):
            m.tris([[(-W / 2, H, z), (W / 2, H, z), (0, H + rise - .1, z)]], [[(0, 0, 1)] * 3], '#4f8a94', WOOD); m.tris([[(W / 2, H, z - .06), (-W / 2, H, z - .06), (0, H + rise - .1, z - .06)]], [[(0, 0, -1)] * 3], WOODC, WOOD)
        for z in np.linspace(-D / 2 + .5, D / 2 - .1, 5): m.box((W, .16, .16), WOODD, WOOD, pos=(0, H, z), solid=False); m.box((.12, rise - .2, .12), WOODD, WOOD, pos=(0, H + rise / 2 - .1, z), solid=False)
        # the long shelf where things people asked for wait, and the bench
        for y in (.95, 1.45, 1.95): m.box((3.6, .05, .4), WOODL, WOOD, .012, pos=(1.9, y, -D / 2 + .28))
        for x in (.2, 1.9, 3.6): m.box((.06, 2.0, .38), WOODC, WOOD, .012, pos=(x, 1.0, -D / 2 + .28), solid=False)
        MARKS['shelf'] = [[*map(float, m.point((.6 + i * .65, .985 if i < 5 else 1.485, -D / 2 + .28)))] for i in range(5)]
        with m.at((W / 2 - .5, 0, .3), yaw=-90):
            m.box((2.6, .09, .8), WOODL, WOOD, .02, pos=(0, .9, 0))
            for x in (-1.15, 1.15):
                for z in (-.3, .3): m.box((.1, .88, .1), WOODC, WOOD, .015, pos=(x, .44, z))
            m.box((2.4, .05, .7), WOODC, WOOD, pos=(0, .3, 0)); mark(m, 'rooms', 'bench', (0, .95, 0))
        with m.at((-W / 2 + .7, 0, -1.8), yaw=90): furniture(m, 'stove', rng)
        with m.at((-W / 2 + .75, 0, .4), yaw=0): furniture(m, 'bed', rng)
        with m.at((-W / 2 + .5, 0, 2.6)): furniture(m, 'barrel', rng)
        m.box((1.7, 1.15, .05), '#b08a5a', CLOTH, .01, pos=(-1.5, 1.6, -D / 2 + .05)) if False else None
        with m.at((-1.55, 1.62, -D / 2 + .06)):            # letter board, first thing you see
            m.box((1.5, 1.0, .05), '#b48c5e', CLOTH, .01); m.box((1.62, .07, .08), WOODC, WOOD, pos=(0, .53, 0)); m.box((1.62, .07, .08), WOODC, WOOD, pos=(0, -.53, 0))
            for sx in (-1, 1): m.box((.07, 1.13, .08), WOODC, WOOD, pos=(sx * .78, 0, 0))
            mark(m, 'rooms', 'letters', (0, 0, .04))
        # somebody lives here
        for i, (c, L) in enumerate((('#b5533f', 1.0), ('#ead9b0', .86), ('#3f6f86', .72), ('#ead9b0', .52), ('#b5533f', .40))):
            m.box((2.5 * (.4 + .6 * L), .012, 1.7 * L), c, CLOTH, .004, pos=(.35, .006 + i * .004, -.7), solid=False)
        with m.at((2.75, 0, -.1), yaw=78): furniture(m, 'chair', rng)
        with m.at((W / 2 - .5, .945, .3), yaw=-90):         # the bench: a lamp's reach of mess
            m.lathe([(0, 0), (.045, 0), (.047, .1), (.042, .1), (.04, .02), (0, .02)], '#c8553d', PLAIN, 12, solid=False)
            for j, (x, z, a, c) in enumerate(((-.5, .05, 8, CREAM), (-.47, .06, -5, SKY), (-.52, .04, 14, OCHRE))):
                with m.at((x, .018 + j * .036, z), yaw=a): m.box((.24, .034, .17), c, CLOTH, .008, solid=False)
            with m.at((.55, .02, .05), yaw=20): m.box((.5, .01, .36), '#e9dcbb', PLAIN, .001, solid=False); m.box((.02, .012, .3), WOODC, WOOD, .003, pos=(.05, .01, 0), solid=False)
            m.lathe([(0, 0), (.06, .0), (.075, .05), (.06, .13), (.035, .17), (.04, .2), (.032, .2), (0, .16)], SKY, PLAIN, 14, solid=False) if False else None
        for y, n, hi in ((1.475, 9, .30), (1.975, 7, .34), (0.30, 0, 0)):      # what's on the other shelves
            x = .35
            while n and x < 3.45:
                k = rng.integers(0, 4); c = rng.choice(['#c8553d', '#3f6f86', '#e0a93f', '#7c9a6d', '#ead9b0'])
                with m.at((x + .1, y, -D / 2 + .28)):
                    if k == 0: m.lathe([(0, 0), (.06, 0), (.07, .02), (.07, .15), (.05, .18), (.055, .19), (.055, .21), (0, .215)], c, GLASS, 14, solid=False)
                    elif k == 1:
                        for j in range(int(rng.integers(2, 5))): h = rng.uniform(.16, .27); m.box((.04, h, .17), rng.choice(['#c8553d', '#3f6f86', '#e0a93f', '#7c9a6d']), CLOTH, .006, pos=(j * .044, h / 2, 0), solid=False)
                        x += .12
                    elif k == 2: m.lathe([(0, 0), (.09, 0), (.105, .16), (.1, .165), (0, .165)], c, METAL, 14, solid=False); m.lathe([(0, .165), (.108, .165), (.108, .185), (0, .2)], CREAM, METAL, 14, solid=False)
                    else:
                        with m.at((0, .09, 0), pitch=90): m.tube([(.085 * math.cos(t), .085 * math.sin(t), rng.uniform(-.02, .02)) for t in np.linspace(0, 18.0, 46)], .013, '#d0b070', CLOTH, 5, solid=False)
                x += rng.uniform(.24, .5)
        for i, (x, c) in enumerate(((-3.2, '#3f6f86'), (-2.75, '#e0a93f'))):           # coats on pegs by the bed
            with m.at((x, 1.72, -D / 2 + .1)):
                m.box((.05, .05, .14), WOODC, WOOD, .01, solid=False); m.grid(lambda u, v, x=x: np.stack([(u - .5) * (.18 + .30 * v ** .5), -.92 * v, .10 + .05 * np.sin(u * 14 + x) * v + .07 * np.sin(u * 3.14)], -1), 14, 8, c, CLOTH, True, solid=False)
        for p in ((-1.2, 2.55, 0), (1.8, 2.55, 1.2)):
            m.tube([(p[0], H, p[2]), (p[0], p[1] + .16, p[2])], .012, '#3a4147', METAL, 5, solid=False)
            with m.at(p): m.lathe([(.02, .2), (.2, .06), (.2, .03), (.05, .16)], GREEN, METAL, 12, solid=False); m.ball(.055, '#ffdc9a', GLOW, (0, .04, 0), solid=False)
            MARKS['lamps'].append([*map(float, m.point((p[0], p[1] - .06, p[2])))])        # below the bulb, or the bulb hides it
        # life preserver, oars, coil, net floats
        with m.at((-W / 2 + .1, 1.7, 2.9), yaw=90): m.tube([(.36 * math.cos(t), .36 * math.sin(t), .05) for t in np.linspace(0, 6.2832, 21)], .075, CHALK, CLOTH, 8, solid=False)
        for i in range(2): m.tube([(-W / 2 + .3 + i * .14, 0, 3.2), (-W / 2 + .12 + i * .14, 2.7, 3.3)], .025, WOODL, WOOD, 6, solid=False)
    # jetty
    m2 = 0
    for i in range(74):
        z = z0 + 3.5 + .15 + i * .3
        if z > -66: break
        m.box((2.6 + rng.uniform(-.06, .06), .07, .27), WOODL if i % 4 else WOODC, WOOD, .014, pos=(0, 1.1 - smooth(-86, -80, z) * .45 + rng.normal(0, .008), z), solid=True)
    for z in np.arange(-87, -65, 3.3):
        for sx in (-1, 1):
            y = float(height(sx * 1.2, z)); t = 1.75 if (round(z * 10) // 33) % 2 else 1.0
            with m.at((sx * 1.36, 0, z)): m.lathe([(.12, y - .4), (.11, t), (.07, t + .05), (0, t + .05)], WOODD, WOOD, 8)
    with m.at((-1.36, .75, -66.2)):
        m.tube([(0, 0, 0), (0, 2.6, 0), (.1, 2.9, 0), (.5, 3.0, 0)], .05, '#3a4147', METAL, 7, solid=False)
        with m.at((.5, 2.72, 0)): m.lathe([(.02, .28), (.17, .14), (.17, .1), (.05, .2)], GREEN, METAL, 10, solid=False); m.ball(.06, '#ffdc9a', GLOW, (0, .1, 0), solid=False); MARKS['lamps'].append([*map(float, m.point((0, .0, 0)))])
    weeds(m, [(sx * 1.6, .35, z) for sx in (-1, 1) for z in np.arange(-92, -84, .4)], rng, 220, (.5, 1.2), .03, '#9a9a4a')
    return m


CHUNKS = dict(ground=ground, civic=civic, walls=walls, props=props, shore=shore, boathouse=boathouse,
              **{f'h_{k}': (lambda k=k: houses(k)) for k in ('upper', 'middle', 'square', 'lower', 'west', 'quay')})


def lite(built):
    """The town without tiles, trim or weed: what casts shadows and shows in the pools."""
    for part, names in dict(square=('civic', 'h_square', 'h_middle', 'props', 'walls'), low=('h_lower', 'h_quay', 'h_upper', 'h_west', 'boathouse')).items():
        m = Mesh()
        for n, src, _ in built:
            if n not in names: continue
            P, N, C, K, S = src.soup()
            a = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2
            # every face of a small thing goes together, so nothing is left with holes
            piece = np.repeat(np.arange(len(src.P)), [len(p) for p in src.P])
            size = np.bincount(piece, a)[piece]
            k = (K != WEED) & (K != TILE) & (size > .45) & (a > 6e-3)
            for l, x in (('P', P), ('N', N), ('C', C), ('K', K), ('S', S)): getattr(m, l).append(x[k])
        yield 'lite_' + part, m


PROBE = dict(lo=(-61, -28.5, -100), step=(2.0, 1.5, 2.0), n=(56, 24, 82))

def probe(job):
    """Light at points in the air, for things that move."""
    k, P, C, lamps = job; n, lo, st = PROBE['n'], np.array(PROBE['lo']), np.array(PROBE['step'])
    y, z, x = np.meshgrid(np.arange(k * n[1] // 4, (k + 1) * n[1] // 4), np.arange(n[2]), np.arange(n[0]), indexing='ij')
    p = (np.stack([x, y, z], -1).reshape(-1, 3) + .5) * st + lo
    s, b, l = Scene(P, C, lamps).bake(p, np.broadcast_to([0, 1.0, 0], p.shape).copy(), 24, 30)
    return np.stack([s, np.clip(b, 0, 1), np.clip(l, 0, 1)], -1).reshape(-1, n[2], n[0], 3)


def make(name):
    MARKS.clear(); MARKS.update(cupboards=[], finds={}, lamps=[], rooms={})       # a worker builds several
    m = CHUNKS[name]()
    return name, m, dict(MARKS)


def bake(job):
    name, m, P, C, lamps, rays = job
    sc = Scene(P, C, lamps)
    if name.startswith('lite'): return name, finish(m, sc, 6.0, 12)
    lim = (lambda q: np.interp(np.linalg.norm(q[..., [0, 2]], axis=-1), [60, 90, 300], [1.5, 4, 40])) if name in ('ground', 'shore') else .4 if name == 'boathouse' else 1.5
    d = finish(m, sc, lim, rays if name not in ('shore',) else 24)
    if m.col: d['col'] = np.concatenate(m.col).reshape(-1, 3)
    return name, d


if __name__ == '__main__':
    import time
    import pickle
    t = time.time(); out = sys.argv[1]; rays = int(sys.argv[2]); only = sys.argv[3:] or list(CHUNKS)    # name chunks to rebuild just those
    os.makedirs('../build/cache', exist_ok=True); open('../build/cache/.gdignore', 'w').close()
    with Pool(4) as pool:
        fresh = pool.map(make, only, chunksize=1)
        for b in fresh: pickle.dump(b, open(f'../build/cache/{b[0]}.mesh', 'wb'))
        built = fresh + [pickle.load(open(f'../build/cache/{n}.mesh', 'rb')) for n in CHUNKS if n not in only]
        marks = {'finds': {}, 'rooms': {}, 'lamps': []}
        for _, _, k in built:
            for a, b in k.items():
                if isinstance(b, dict): marks.setdefault(a, {}).update(b)
                elif isinstance(b, list): marks[a] = marks.get(a, []) + [q for q in b if q not in marks.get(a, [])]
        print('built %.1fs' % (time.time() - t), {n: sum(map(len, m.P)) for n, m, _ in built})
        # weeds don't block light; everything else does
        occP = np.concatenate([np.concatenate([p for p, k in zip(m.P, m.K) if k[0] != WEED or n == 'shore']) for n, m, _ in built])
        occC = np.concatenate([np.concatenate([p for p, k in zip(m.C, m.K) if k[0] != WEED or n == 'shore']) for n, m, _ in built])
        lamps = [(l, 4.4) for l in marks['lamps']]
        res = dict(pool.imap_unordered(bake, [(n, m, occP, occC, lamps, rays) for n, m, _ in sorted(fresh, key=lambda b: -sum(map(len, b[1].P)))] + [(n, m, occP, occC, lamps, 12) for n, m in lite(built)], chunksize=1))
        if not sys.argv[3:]:                          # a stack of slices, buried points borrowing from their brightest neighbour
            v = np.concatenate(pool.map(probe, [(k, occP, occC, lamps) for k in range(4)])); w = v.copy()
            for ax in range(3):
                for s in (-1, 1): w = np.maximum(w, np.roll(v, s, ax))
            v = np.where(v[..., :1] < .02, w * .8, v)
            from PIL import Image
            Image.fromarray((np.clip(v, 0, 1).reshape(-1, v.shape[2], 3) ** .5 * 255).astype('uint8'), 'RGB').save('../build/probe.png')
        for n, d in res.items(): pickle.dump(d, open(f'../build/cache/{n}.bake', 'wb'))
        for n in CHUNKS:
            if n not in res: res[n] = pickle.load(open(f'../build/cache/{n}.bake', 'rb'))
    marks['probe'] = PROBE
    write(out, res, marks)
    print('done %.1fs' % (time.time() - t), {n: (len(d['p']), len(d['i'])) for n, d in res.items()}, os.path.getsize(out) // 1000, 'kB')
