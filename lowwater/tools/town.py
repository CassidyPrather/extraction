"""The drowned town. y = 0 is the full lake. North (-z) is uphill and the home
shore, south (+z) runs down to the old river, the dam is east, the sun sets west."""
import gc, sys, math, json, os, copy, re
from multiprocessing import Pool
import numpy as np
from embreex import rtcore_scene as rs
from scipy.spatial import cKDTree
from embreex.mesh_construction import TriangleMesh
from kit import *
import places
import props as pr
from boats import hull
import church, dam, fields, fronts, gables
import rooms as dressing
import underfoot
from props import lamp_post, plank_door
from trees import leaf_tree

UPPER, SQUARE, LOWER, QUAY, RIVER = -10.5, -17.5, -21.5, -25.0, -28.0
FLOOD = 0.0
BRASSY = '#b98a3a'
STEPS = [(-24, UPPER, SQUARE), (16, SQUARE, LOWER), (35, LOWER, QUAY)]
RAMP = (-46.0, -36.0)      # the Long Hill, x range
EAST = 44.0
BACK = -7.0                  # top of the wall that holds the lakebed off the upper row


def hill(z): return UPPER - (z + 40) * 0.1726


def terrace(z):
    y = UPPER
    for s, _, lo in STEPS: y = np.where(z > s + (-0.5 if lo == LOWER else 0.5), lo, y)       # the arches run back under the square
    return y


def banked(x, z, t):
    """Past the end of a wall there is nothing to hold the ground up: it lies as a bank, steepest at the wall's own corner, and some of it has come round to the front."""
    for z0, hi, lo in ((-23.2, UPPER, SQUARE), (16.6, SQUARE, LOWER), (35.8, LOWER, QUAY)):
        w = np.maximum(x - 45.0, 0); up, dn = np.minimum(w * 1.2, 1.25 * (hi - lo)) + .05, np.minimum(w * .6, .5 * (hi - lo)) + .05
        t = np.where((x > 45) & (np.abs(z - z0) < 11), hi + (lo - hi) * smooth(z0 - up, z0 + dn, z), t); t = np.where((z > z0) & (z < z0 + 6), np.maximum(t, lo + .40 * (hi - lo) * smooth(1, 0, np.hypot((x - 45) / 2.6, (z - z0) / 2.6))), t)
    return t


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
    crest = fbm(np.stack([x * .0075 + .8, z * 0 + 6.3, z * .0035], -1), 3); fold = np.abs(fbm(np.stack([x * .012 + z * .004, z * 0 + 11.7, z * .003], -1), 2) - .5)          # the far side: hills behind hills, with gullies running down between them
    wild = wild + far * 9 + smooth(222, 335, z) * (4 + 62 * np.clip(crest - .30, 0, 1)) - smooth(208, 250, z) * (1 - smooth(300, 380, z)) * 5 * smooth(.09, 0, fold)
    wild = wild + (BACK - .12 - wild) * smooth(-72, -61, z) * smooth(RAMP[1] - .5, RAMP[1] + 5, x) * (1 - smooth(60, 76, x)) * (z < -59.5)          # nearly level along the top of the wall behind the upper row
    y = wild
    town = (x > RAMP[0] - 14) & (x < EAST + 0.5) & (z > -62) & (z < 50.5)
    r = hill(z)
    t = banked(x, z, terrace(z))
    # the ramp eases level where it meets each terrace
    for zc, yc in ((-40, UPPER), (0.5, SQUARE), (23.7, LOWER), (44, QUAY)):
        r = np.where(np.abs(z - zc) < 5, yc + (r - yc) * smooth(1.5, 5, np.abs(z - zc)), r)
    street = np.where(x < RAMP[1] + 0.5, r, t)
    # houses west of the ramp stand on their own ground
    edge = np.minimum.reduce([smooth(RAMP[0] - 14, RAMP[0] - 9, x), np.where(x > RAMP[1] + .5, z > -59.5, smooth(-64, -58, z) + (z > -58)), 1 - smooth(50, 51, z)])
    y = np.where(town, wild + (street - wild) * np.clip(edge, 0, 1), y)
    e = smooth(EAST + 0.5, EAST + 16, x)
    y = np.where((x >= EAST + 0.5) & (z > -59.5) & (z < 50.5), t + (wild - t) * e, y)
    road = QUAY + .07 - 1.3 * np.maximum(0, 67.9 - z) - .8 * np.maximum(0, np.abs(x + 41) - 3.1)          # the bank the bridge comes down on, till the hill takes the road over
    y = y + np.where(z < 46.3, .15 * smooth(43.6, 45.8, z) * (1 - smooth(2.5, 3.5, np.abs(x + 41))), 0)          # and the quay comes up to the bridge
    return np.where((z > 62) & (z < 84), np.maximum(y, road), y)


# ------------------------------------------------------------------ parts ---
def window(m, x, y, w, h, shut, rng, glass=True, arch=0.0, frame=CHALK, room=9., floor=None, broken=None):
    """In a wall's local frame; the opening's lower left is (x, y). floor: how high the floor is behind it, if the shader is to show you the room."""
    with m.at((x + w / 2, y, 0)):
        s = m.solid; m.solid = False
        m.box((w + 0.34, 0.12, 0.30), STN, STONE, pos=(0, -0.05, 0.04))
        if arch == 0: m.box((w + 0.3, 0.2, 0.16), STN, STONE, pos=(0, h + 0.09, 0.0))
        for sx in (-1, 1): m.box((0.13, h + 0.04, 0.13), STN, STONE, pos=(sx * (w / 2 + 0.05), h / 2, 0.0))
        if broken is not None: pr.smashed(m, w, h, frame, broken)          # a Heron has had its head in here
        else:
            m.box((0.05, h, 0.06), frame, WOOD, 0.01, pos=(0, h / 2, -0.2))
            for q in (0.36, 0.7): m.box((w, 0.045, 0.05), frame, WOOD, 0.01, pos=(0, h * q, -0.2))
        for sx in (-1, 1): m.box((0.06, h, 0.07), frame, WOOD, 0.01, pos=(sx * (w / 2 - 0.03), h / 2, -0.2))
        if h > 1.9:                                          # a pair of glazed doors: panels below, and a knob
            for sx in (-1, 1): m.box((w / 2 - .05, .46, .040), frame, WOOD, .006, pos=(sx * w / 4, .28, -.2)); m.box((w / 2 - .17, .30, .012), frame, WOOD, .004, pos=(sx * w / 4, .29, -.176))
            m.ball(.022, pr.BRASS, METAL, (.045, 1.02, -.145), .8, 9, 6)
        for q in (0.03, h - 0.03): m.box((w, 0.06, 0.064), frame, WOOD, 0.01, pos=(0, q, -0.2))
        if glass and floor is None: m.quad((-w / 2, 0, -0.21), (w / 2, 0, -0.21), (w / 2, h, -0.21), (-w / 2, h, -0.21), '#26363c', GLASS, (0, 0, 1))
        elif glass:                                          # its colour isn't one: how far across, whose house, how wide (see parlour() in shaders/paint.gdshaderinc)
            q = np.array([(-w / 2, 0, -.21), (w / 2, 0, -.21), (w / 2, h, -.21), (-w / 2, h, -.21)]); no = 10 + int(abs(m.point((0, 0, 0)) @ (37.1, 53.3, 71.7))) % 230; c = np.array([(u, (no / 255) ** 2, (w / 2) ** 2) for u in (0, 1, 1, 0)]); i = np.array([(0, 1, 2), (0, 2, 3)])
            m.tris(q[i], np.tile((0., 0., 1.), (2, 3, 1)), c[i], GLASS, (q[:, 1] + y - floor)[i]); m.G[-1] = m.G[-1] + .3
        if shut:
            for sx in (-1, 1):
                if rng.random() < 0.08: continue
                ang = rng.choice([4, 9, 16, 38]) if rng.random() < 0.8 else 150
                with m.at((sx * (w / 2 + 0.06), 0, 0.09), yaw=-sx * ang, roll=rng.normal(0, 1.2)):
                    sw = min(w / 2 + .05, room - w / 2 - .075)          # wide enough to meet when they're shut
                    j = len(m.P); pr.shutter(m, sx, sw, h, shut, rng); STIFF.append((m, j, len(m.P), m.point((0, 0, 0)), m.point((0, h, 0))))
        m.solid = s


KILNS = {4: '#8c5e47', 10: '#8c5e47', 14: '#9a5a40', 30: '#8c5e47', 43: '#9a5a40', 47: '#8c5e47', 13: SLATE, 40: SLATE}          # by house: whose tiles came from where
CORNERS = {**dict.fromkeys((3, 8, 14, 22, 31, 34, 41, 45), 'limed'), **dict.fromkeys((5, 10, 12, 20, 32, 43, 46), 'band')}          # and who left the corner stones bare, limewashed over them, or had a mason who drew a plain band


def quoins(m, w, d, h, sides=((-1, 1), (1, 1), (-1, -1), (1, -1)), way=None, wall=None):
    for sx, sz in sides:
        y, k = 0.6, 0
        if way == 'band':
            c = np.asarray(rgb(wall)) * .45 + np.asarray(rgb(CHALK)) * .55; a = .44
            m.box((a, h - .85, .30), c, PLASTER, .02, pos=(sx * (w / 2 - a / 2 + .04), .6 + (h - .85) / 2, sz * (d / 2 - .11)), solid=False); m.box((.30, h - .85, a - .02), c, PLASTER, .02, pos=(sx * (w / 2 - .112), .6 + (h - .85) / 2, sz * (d / 2 - a / 2 + .028)), solid=False); continue
        while y < h - 0.2:
            a, b = (0.62, 0.36) if k % 2 else (0.36, 0.62)
            c = STN if k % 3 else STN2                      # two flat stones to a corner: one solid block would come out inside the room
            if way: c = np.asarray(rgb(wall)) * (.80 + .05 * (k * 7 % 3)) + np.asarray(rgb(c)) * .16
            m.box((a, .36, .30), c, STONE, .035, pos=(sx * (w / 2 - a / 2 + .05), y + .19, sz * (d / 2 - .10)), solid=False); m.box((.30, .36, b - .02), c, STONE, .035, pos=(sx * (w / 2 - .102), y + .19, sz * (d / 2 - b / 2 + .038)), solid=False)
            y += 0.40; k += 1


def rooted(m, pts, near=.45):
    """The same places moved onto the nearest thing already built there; dropped if there's nothing within reach."""
    R, o = m.stack[-1]; W = np.asarray(pts, float) @ R.T + o; lo, hi = W.min(0) - near, W.max(0) + near
    T = [p[((p.max(1) > lo) & (p.min(1) < hi)).all(1)] for p, k in zip(m.P, m.K) if k[0] != WEED and len(p)]; T = np.concatenate([t for t in T if len(t)] or [np.zeros((0, 3, 3))]); out = []
    for w in W:
        t = T[((T.max(1) > w - near) & (T.min(1) < w + near)).all(1)]
        if not len(t): continue
        a, e, f = t[:, 0], t[:, 1] - t[:, 0], t[:, 2] - t[:, 0]; n = np.cross(e, f); nn = (n * n).sum(1) + 1e-12; d = w - a; u = (np.cross(d, f) * n).sum(1) / nn; v = (np.cross(e, d) * n).sum(1) / nn; ins = (u >= 0) & (v >= 0) & (u + v <= 1)
        c = [np.where(ins[:, None], a + e * u[:, None] + f * v[:, None], 1e9)]
        for i, j in ((0, 1), (1, 2), (2, 0)): g = t[:, j] - t[:, i]; s = np.clip(((w - t[:, i]) * g).sum(1) / ((g * g).sum(1) + 1e-12), 0, 1); c.append(t[:, i] + g * s[:, None])
        c = np.concatenate(c); q = np.linalg.norm(c - w, axis=1); k = q.argmin()
        if q[k] < near: out.append((c[k] - o) @ R / (np.linalg.norm(R[0]) ** 2))
    return np.array(out)


def cast_off(rng, pts, n, length):
    """A generator of its own for the weed. The town's own throws the dice it always threw here, or every house after this one would come out different."""
    own_ = np.random.default_rng([pts, n, round(length[1] * 100)])
    while n > 0:
        rng.integers(pts); rng.uniform(); k = int(min(n, rng.integers(9, 18))); n -= k; rng.normal(size=2); rng.random()
        for _ in range(k): rng.normal(size=2); rng.uniform(size=3); rng.normal(size=7); rng.normal(size=12); rng.uniform(size=15)
        rng.random()
    return own_


def hank(m, pts, rng, n, length=(.5, 1.6), width=.045, color=WEEDC):
    """Weed the lake left hanging: strands gathered at a tuft, ragged, twisting a little, wet ends drawn to a point."""
    pts = rooted(m, pts); K = 7; q = np.linspace(0, 1, K + 1) ** 1.15; P, N, S, C = [], [], [], []
    if not len(pts): return
    rng, n = cast_off(rng, len(pts), n, length), round(n * 1.45)
    while n > 0:
        root = pts[rng.integers(len(pts))]; big = rng.uniform(.45, 1.15); k = int(min(n, rng.integers(13, 26))); n -= k; drift = rng.normal(0, .07, 2); base = rgb(color) * (1 - (t := rng.random() * .6)) + rgb(WEEDL) * t
        for j in range(k):
            off = rng.normal(0, .035, 2); L = rng.uniform(*length) * big * math.exp(-(np.linalg.norm(off) / .06) ** 2 * .5); w = width * (.12 + .30 * rng.random() ** 1.6);          # most of them string, a few of them finger-wide
            a = rng.uniform(0, 2 * math.pi) + np.cumsum(rng.normal(0, .32, K + 1)); g = 1 + 1.6 * np.sin(np.minimum(q * 4, 1) * math.pi) * .12
            c = root + np.stack([off[0] * (1 + 1.1 * np.sqrt(q)) * g + drift[0] * q * q * L, .015 - L * q, off[1] * (1 + 1.1 * np.sqrt(q)) * g + drift[1] * q * q * L], 1); c[1:, [0, 2]] += np.cumsum(rng.normal(0, .010, (K, 2)), 0)
            side = np.stack([np.cos(a), 0 * a, np.sin(a)], 1); W = w * np.sin(np.clip(.16 + q * .95, 0, 1) * math.pi) ** .7 + .0015; W[-1] = .001; l = c - side * (W * rng.uniform(.7, 1.25, K + 1))[:, None]; r = c + side * (W * rng.uniform(.7, 1.25, K + 1))[:, None]; f = np.stack([-side[:, 2], 0 * a + .35, side[:, 0]], 1); f /= np.linalg.norm(f, axis=1, keepdims=True)
            tint = base * rng.uniform(.62, 1.25); col = tint * (.50 + .62 * q)[:, None]; h = -L * q
            for o in (1, -1):
                A = (l, r) if o > 0 else (r, l); fn = f * (o, 1, o); e_ = side * (.75 if o > 0 else -.75)
                for V, out in ((np.stack([A[0], A[1]], 1), P), (norm(np.stack([fn - e_, fn + e_], 1)), N), (np.stack([col, col], 1), C), (np.stack([h, h], 1), S)):
                    out.append(np.concatenate([np.stack([V[:-1, 0], V[1:, 1], V[:-1, 1]], 1), np.stack([V[:-1, 0], V[1:, 0], V[1:, 1]], 1)]))
        m.ball(.022 + .010 * rng.random(), base * .5, PLAIN, tuple(root), .6, 10, 7, solid=False)
    if P: m.tris(np.concatenate(P), np.concatenate(N), np.concatenate(C), WEED, np.concatenate(S), False)


def weeds(m, pts, rng, n, length=(0.5, 1.6), width=0.045, color=WEEDC, hang=False, on=None, keep=None):
    """Ribbons of waterweed. sway = how far along the blade. on: how high the ground is where each one stands."""
    if hang: return hank(m, pts, rng, n, length, width, color)
    pts = np.asarray(pts, float); P, N, S, C = [], [], [], []; root, big, run = None, 1.0, 0.0; k = 5
    old, rng = rng, np.random.default_rng(int(abs(pts[:, [0, 2]]).sum() * 100) + n)
    for b in range(n): b % 14 or (old.integers(len(pts)), old.uniform()); old.normal(size=3); old.uniform(size=6)          # as many of the town's dice as it always took
    for b in range(n):          # built as the lake leaves it: flat on the ground, combed the way the water went. Under water the shader stands it up
        if b % 14 == 0: root, big = pts[rng.integers(len(pts))], rng.uniform(.5, 1.15); run = 2.2 * float(noise(np.array([[root[0] * .05, 3., root[2] * .05]]))[0]) - 1.1
        p = root + rng.normal(0, .10, 3) * (1, 0, 1); L = rng.uniform(*length) * big; w = width * (.10 + .42 * rng.random() ** 1.7); a = run + rng.normal(0, .34); bow = rng.normal(0, .9)
        tint = (rgb(color) * (1 - (t := rng.random() * .8)) + rgb(WEEDL) * t) * rng.uniform(.50, 1.0); q = np.linspace(0, 1, k + 1); g = a + bow * q ** 2; way = np.stack([np.cos(g), 0 * g, np.sin(g)], 1); side = np.stack([-np.sin(g), 0 * g, np.cos(g)], 1)
        for _ in range(8 if keep else 0):          # not into a wall, nor in at a door
            if keep(p + np.outer(np.linspace(0, 1, 5), (math.cos(a + bow * .5) * L, 0, math.sin(a + bow * .5) * L))).all(): break
            a += math.pi / 4; g = a + bow * q ** 2; way = np.stack([np.cos(g), 0 * g, np.sin(g)], 1); side = np.stack([-np.sin(g), 0 * g, np.cos(g)], 1)
        else:
            if keep: continue
        c = p + np.concatenate([[(0, 0, 0)], np.cumsum(way[:-1] * L / k, 0)]) * .92; W = (w * np.sin(np.clip(.22 + q * .80, 0, 1) * math.pi) ** .7 + .001)[:, None]; W[-1] = .001; W[0] *= .22; l, r = c - side * W, c + side * W
        up = .006 + .012 * rng.random() + .012 * np.sin(q * math.pi * rng.uniform(1, 2.4)) ** 2
        for V in (l, r): V[:, 1] = (on(V.T) if on else p[1]) + up
        n_ = norm(way * .35 + (0, 1, 0) + side * .10); col = tint * (.62 + .38 * q)[:, None]; h = np.round(L * q * 256) / 256          # which edge of the blade it is goes in with how far along it is: the shader has to lift both the same way
        for V, out in ((np.stack([l, r], 1), P), (norm(np.stack([n_ - side * .5, n_ + side * .5], 1)), N), (np.stack([col * .72, col * 1.12], 1), C), (np.stack([h, h + 1 / 512], 1), S)): out.append(np.concatenate([np.stack([V[:-1, 0], V[:-1, 1], V[1:, 1]], 1), np.stack([V[:-1, 0], V[1:, 1], V[1:, 0]], 1)]))
    if P: m.tris(np.concatenate(P), np.concatenate(N), np.concatenate(C), WEED, np.concatenate(S), False)


def furniture(m, kind, rng, **k):
    with m.tag(kind): pr.KINDS[kind](m, rng, **k)

def stand(m, name, x, y, z, yaw, rng, *a, **k):
    """Put one of tools/props.py somewhere."""
    with m.at((x, y, z), yaw=yaw), m.tag(name): getattr(pr, name)(m, rng, *a, **k)


ROOMS = dict(school=('#dfe3cc', '#5f8071', '#c9b071'), bakery=('#f0dfb8', '#b0603f', '#e8c987'), blue=('#cfdde0', '#4f7893', '#e6dcc0'), apothecary=('#e6e2c8', '#6f8a5e', '#d8c9a0'), mill=('#e9dfc9', '#8f7f63', '#c9b48a'))          # limewash above, a painted dado, and the line between


DADO = .92
def skirt(m, L, T, doors, lime, dado, line, up, side, cuts=()):
    """What dresses the inside of a wall: a painted dado as high as the sills with a line along its top, and a skirting board on each floor."""
    e = T - .012; gaps = sorted((o[0], o[2]) for o in doors); xs = [e] + [q for g in gaps for q in g] + [L - e]; z = -T - .009
    for a, b in zip(xs[::2], xs[1::2]):
        if b - a < .05: continue
        Q = [a, *(q for q in cuts if a + .001 < q < b - .001), b]          # in step with the wall above
        for u, v in zip(Q, Q[1:]):
            m.quad((v, .84, z + .007), (u, .84, z + .007), (u, DADO + .03, z + .007), (v, DADO + .03, z + .007), line, PLASTER, (0, 0, -1), solid=False)          # strips so thin don't quite meet when the house is bent
            for y0, y1, c in ((0, .86, dado), (.86, .885, line), (.885, .91, lime), (.91, DADO, line)): m.quad((v, y0, z), (u, y0, z), (u, y1, z), (v, y1, z), c, PLASTER, (0, 0, -1))          # there's no wall behind it, or from far off the one would show through the other
            m.quad((u, DADO, z), (v, DADO, z), (v, DADO, -T), (u, DADO, -T), line, PLASTER, (0, .35, -.94), solid=False)          # shaded as the wall is: a finger deep in its lee, no light from outside gets on it
        for x, s in ((a, -1), (b, 1)):          # its edge, where it ends at a door
            if any(abs(x - q) < .01 for g in gaps for q in g): m.quad((x, 0, -T), (x, 0, z), (x, DADO, z), (x, DADO, -T), dado, PLASTER, (s, 0, 0), solid=False)
        m.box((b - a, .13, .022), WOODC, WOOD, .006, pos=((a + b) / 2, .095, -T - .010), solid=False, fine=True)
    if up and side == 2: m.box((L - 2 * e, .15, .022), WOODC, WOOD, .006, pos=(L / 2, up + .125, -T - .010), solid=False, fine=True)


def house(m, x, z, base, w, d, n, yaw, wall, roof=TERRA, shut=GREEN, seed=0, door=0.5, inside=None,
          ridge='x', holes=(), chimney=True, balcony=False, sign=None, sh=2.9, door_color=None, back=True, ad=None, name=None):
    """Front faces local +z. `door` is where along the front, 0..1, or None."""
    rng = np.random.default_rng(seed); roof = KILNS.get(seed, roof)
    start = len(m.P); fitted = []
    c0 = len(m.col); old = {k: {n: list(v) for n, v in MARKS[k].items()} for k in ('finds', 'rooms', 'odds')}
    MARKS.setdefault('lots', []).append([x, z, base, w, d, yaw, seed])
    H = n * sh; T = .35
    lime, dado, line = ROOMS.get(inside, (CHALK if inside else DARK, None, None)); inner = lime
    shell = Mesh.at
    with m.at((x, base, z), yaw=yaw):
        doors, tops = [], {}
        for side, (L, yw, off) in enumerate([(w, 0, d / 2), (d, 90, w / 2), (w, 180, d / 2), (d, -90, w / 2)]):
            with m.at((0, 0, 0), yaw=yw):
                with m.at((-L / 2, 0, off)):
                    ops, wins = [], []
                    k = max(1, int((L - .9) // 2.05)); k -= k > 1 and L / (k + 1) < 2.16          # room between two windows for a shutter of each
                    xs = [L * (i + 1) / (k + 1) for i in range(k)] if k > 1 else [L / 2]
                    dx = None; bx = min(xs, key=lambda q: abs(q - L / 2)) if balcony and side == 0 else None          # which one gives onto the balcony
                    if side == 0 and door is not None:
                        dx = min(xs, key=lambda q: abs(q - door * L))
                    for f in range(n):
                        for q in xs:
                            if inside == 'blue' and side == 3 and f == 1: q = L - q          # clear of the flue
                            if f == 0 and q == dx:
                                ops.append((q - .58, 0, q + .58, 2.3, .4)); doors.append((q - L / 2, off)); continue
                            if side in (1, 3) and rng.random() < .35: continue
                            if side == 2 and (not back or rng.random() < .25): continue
                            if inside and (side == 2 or (side == 1 and f == 0)): continue
                            ww, wh, y0 = (.95, 1.35, f * sh + .95) if f < n - 1 or n == 1 else (.8, 1.05, f * sh + 1.0)
                            if inside and f == 0: ww, wh, y0 = 1.05, 1.4, .95
                            if f == 1 and q == bx: ww, wh, y0 = 1.0, 2.05, sh + .08; bal = q - L / 2
                            ops.append((q - ww / 2, y0, q + ww / 2, y0 + wh)); wins.append((q - ww / 2, y0, ww, wh))
                    m.wall(L, H, ops, T, wall, inner, inset=T - .02, bare=(.86, sh + .30, L - .86, H - .38) if side == 2 and ad else None, low=DADO if dado else 0)          # what is painted there is the wall
                    for a, b, ww, wh in wins: MARKS.setdefault('panes', []).append([*map(float, m.point((a + ww / 2, b + wh / 2, -.21))), *map(float, m.point((a + ww / 2, b + wh / 2, .79))), float(ww), float(wh)])
                    tops[side] = [m.point((q, H, 0)) for q in sorted({0., L, *(q for o in ops for q in (o[0], o[2], *([(o[0] + o[2]) / 2] if len(o) > 4 else [])))})]
                    WINS[side] = [(a - L / 2, a + ww - L / 2) for a, b, ww, wh in wins if b < sh]
                    if dado: skirt(m, L, T, [o for o in ops if o[1] < .5], lime, dado, line, (n > 1) * sh, side, sorted({q for o in ops for q in (o[0], o[2], *([(o[0] + o[2]) / 2] if len(o) > 4 else []))}))
                    for (a, b, ww, wh) in wins: window(m, a, b, ww, wh, shut if rng.random() < .85 else None, rng, glass=not (inside and rng.random() < 9), room=L / (k + 1) / 2, floor=None if inside else int(b / sh) * sh, broken=np.random.default_rng(int(abs(a * 977 + b * 131)) + seed * 7 + side) if inside else None)
                    if dx is not None:
                        q0 = dx - .58
                        for sx in (-1, 1): m.box((.24, 2.1, .22 if inside else .42), STN, STONE, pos=(dx + sx * .66, 1.02, 0 if inside else -.10), solid=False)          # four centimetres into the opening, like the arch, so the plaster behind never shows, not even from far off
                        pr.arch(m, dx, 1.9, .58, .4, 7, .235, -.12 if inside else -.30, .12, STN, CHALK, rng, lap=.04)
                        m.box((1.5, .14, .5), STN2, STONE, pos=(dx, .0, .2))
                        m.box((1.14, .14, .46), STN2, STONE, .01, pos=(dx, -.004 if not inside else -.026, -.24), solid=False)          # and on under the leaf
                        out = m.point((dx, 0, .75)); drop = base - float(lies(out[0], out[2])) - .07          # steps, where the street lies lower
                        for i in range(1, 1 + max(0, math.ceil((drop - .06) / .17))): m.box((1.5 + .24 * i, .17, .5 + .28 * i), STN2 if i % 2 else STN, STONE, .02, pos=(dx, .07 - .17 * i - .085 + .015, .2 + .14 * i))
                        n_ = max(0, math.ceil((drop - .06) / .17)); foot = -.07 - .17 * n_ + .015; hw_, zo = .75 + .12 * n_, .45 + .28 * n_          # the lowest is bedded on the street, however the street slopes
                        low = min(float(lies(*m.point((dx + s_ * hw_, 0, z_))[[0, 2]])) for s_ in (-1, 0, 1) for z_ in (.1, zo)) - base - .06
                        if low < foot: m.box((2 * hw_ + .03, foot - low + .03, .53 + .28 * n_), STN2, STONE, .02, pos=(dx, (foot + .03 + low) / 2, .2 + .14 * n_))
                        plank_door(m, q0, 0.05, 1.12, 2.24, door_color or shut, 135 if inside else 0, rng, arch=(1.9 - .05, .58, .4))
                        if not inside: m.quad((dx - .85, -.05, -.43), (dx + .85, -.05, -.43), (dx + .85, 2.55, -.43), (dx - .85, 2.55, -.43), '#100c0a', PLAIN, (0, 0, 1), solid=False)          # a shut house is dark, and it shows between the boards
                    # plinth, string courses
                    segs = [(0, L)] if dx is None else [(0, dx - .775), (dx + .775, L)]
                    if side % 2 == 0: segs = [(a - .086 * (a == 0), b + .086 * (b == L)) for a, b in segs]          # and round the corner, or there's a slot down it
                    for a, b in segs: m.box((b - a, .68, .14), STN2, STONE, .04, pos=((a + b) / 2, .26, .02), solid=False)
                    for f in range(1, n): m.box((L + .06, .11 - .009 * (side % 2), .09), STN, STONE, .025, pos=(L / 2, f * sh, .02), solid=False)          # not quite one height, or at the corner two tops share a place
                    # stains of bare brick where plaster has gone
                    got, bald = [], []
                    luck = np.random.default_rng(seed * 31 + 7).random(); own_ = np.random.default_rng(seed * 31 + side); many = 0 if luck < .34 else 2 if luck < .72 else 4; took = 0          # a third of the houses are sound. The rest have lost it where the wet gets in: from the ground up, and under the eaves
                    for _ in range(14):                       # clear of the corners, the windows, the ledges and one another
                        a, b = rng.uniform(.30, .62), rng.uniform(.20, .36); px, py = rng.uniform(.75 + a * 1.4, max(L - .75 - a * 1.4, .76 + a * 1.4)), rng.uniform(.75 + b * 1.4, H - .3 - b * 1.4); A, B = a * 1.4 + .1, b * 1.4 + .1
                        if px > L - .75 - a * 1.4 or any(o[0] - A - .55 < px < o[2] + A + .55 and o[1] - B - .15 < py < o[3] + B + .25 for o in ops) or any(abs(py - f * sh) < B for f in range(1, n)) or any(abs(px - x_) < 1.6 and abs(py - y_) < 1.0 for x_, y_ in got) or side == 2 and ad and py > sh: continue
                        got.append((px, py)); pr.fallen(Mesh(), wall, rng, a, b)
                        if len(got) == 2: break
                    for _ in range(60 if many else 0):
                        low = own_.random() < .72; a, b = own_.uniform(.42, .95) if low else own_.uniform(.35, .70), own_.uniform(.18, .34) if low else own_.uniform(.14, .24); A, B = a * 1.4 + .1, b * 1.4 + .1; px, py = own_.uniform(.75 + a * 1.4, max(L - .75 - a * 1.4, .76 + a * 1.4)), own_.uniform(.75, 1.15) + b * 1.4 if low else H - .3 - b * 1.4 - own_.uniform(0, .15)
                        if px > L - .75 - a * 1.4 or any(o[0] - A - .55 < px < o[2] + A + .55 and o[1] - B - .15 < py < o[3] + B + .25 for o in ops) or any(abs(py - f * sh) < B for f in range(1, n)) or any(abs(px - x_) < A + A_ + .1 and abs(py - y_) < B + B_ for x_, y_, A_, B_ in bald) or side == 2 and ad and py > sh: continue
                        bald.append((px, py, A, B)); took += 1
                        with m.at((px, py, 0)): pr.fallen(m, wall, own_, a, b)
                        if took == many: break
                    if side == 2 and ad: ad(m, L, sh, H, wall)
                    if side == 0 and name: pr.house_name(m, L, sh, wall, name)
                    put = len(m.P); fronts.dress(m, side, L, H, n, sh, seed, ops, wins, dx, wall, lambda x_, z_: float(lies(*m.point((x_, 0, z_))[[0, 2]], False)) - base, lambda p, k_, l_, r_: weeds(m, p, r_, k_, l_, .03, hang=True), ridge, inside, balcony, sign, ad, name)
                    gables.dress(m, side, L, H, n, sh, seed, ops, xs, bald, ridge, back, inside, ad, wall); fitted.append((put, len(m.P)))
        m.box((w + .30, 3.4, d + .30), STN2, ASHLAR, .02, pos=(0, -1.712, 0))      # footings, a little wider than the plinth they carry, clear of the dark under the floorboards, for where the ground falls away
        quoins(m, w, d, H, way=CORNERS.get(seed), wall=wall)
        # floors and what is in them
        for f in range(n + (0 if inside else 1)):
            if inside and f > 0: continue
            if not inside and f in range(1, n): continue
            u, v = w / 2 - .12, d / 2 - .12; q = ((-u, f * sh + .03, v), (u, f * sh + .03, v), (u, f * sh + .03, -v), (-u, f * sh + .03, -v))          # let into the walls, but not through them where they bow in
            m.quad(*q, WOODC if inside else DARK, WOOD, (0, 1, 0))
            if inside:
                pr.drop(m)
                if inside in ('bakery', 'apothecary'): boards(Mesh(), *q, int(d / .21), rng, WOODL); m.quad(*(np.array(q) - (0, .008, 0)), '#5d4c36', STONE, (0, 1, 0), solid=False); tiled(m, inside, 2 * u, 2 * v, f * sh + .03)          # an oven stands on no boards, and a chemist wants a floor to be washed
                else: boards(m, *q, int(d / .21), rng, WOODL, .0055)          # the ground under it comes within a finger of the boards
        if inside and roof:                              # a plate on the wall head, up to the tiles, so no daylight comes in under the eaves
            for s in (-1, 1): m.box(((w - .1, .17, .21) if ridge == 'x' else (.21, .17, d - .1)), WOODD, WOOD, .015, pos=((0, H + .035, s * (d / 2 - .305)) if ridge == 'x' else (s * (w / 2 - .305), H + .035, 0)), solid=False)          # no taller, or it comes out through the tiles
            with m.at((0, H, 0), yaw=0 if ridge == 'x' else 90):        # and a timber up each rake
                l_, d_ = (w, d) if ridge == 'x' else (d, w); r_ = d_ / 2 * math.tan(math.radians(31))
                for sx in (-1, 1):
                    for sz in (-1, 1): pr.beam(m, (sx * (l_ / 2 - T - .08), -.06, sz * (d_ / 2 - .05)), (sx * (l_ / 2 - T - .08), r_ - .06, 0), .16, .30, WOODD, rng, .012, .1)
                for t in (-1, 1):                         # and two ties from wall to wall, or the roof would push them apart
                    m.box((.15, .20, d_ - .5), WOODD, WOOD, .015, pos=(t * l_ / 6, .03, 0), solid=False, fine=True)
        if inside: rooms(m, w, d, n, sh, inside, rng); dressing.dress(m, inside, w, d, n, sh)
        rng2 = np.random.default_rng(int(w * 100 + d * 10) + n)
        # roof
        over, pitch = .5, math.radians(31)
        L, D = (w, d) if ridge == 'x' else (d, w)
        with m.at((0, H, 0), yaw=0 if ridge == 'x' else 90):
            rise = (D / 2) * math.tan(pitch)
            for sx in (-1, 1):
                R_, t_ = m.stack[-1]; foot = max(((np.array(q_) - t_) @ R_ for q_ in tops.values()), key=lambda q_: q_[:, 0].mean() * sx); cuts = [-D / 2, *sorted(z_ for z_ in foot[:, 2] if abs(z_) < D / 2 - .001), D / 2]          # cut where the wall below it is cut, or the joint opens when the house leans
                within = sorted({*cuts, T - .032 - D / 2, D / 2 - T + .032})
                for x_, s_, q_, c_ in ((sx * L / 2, sx, cuts, wall), (sx * (L / 2 - T), -sx, within, inner)): m.tris([[(x_, 0, a_), (x_, 0, b_), (x_, rise, 0)] for a_, b_ in zip(q_, q_[1:])], [[(s_, 0, 0)] * 3] * (len(q_) - 1), c_, PLASTER)
            for sz in (-1, 1):
                ez, ey = sz * (D / 2 + over), -over * math.tan(pitch)
                a, b = (-L / 2 - over * .7, ey, ez), (L / 2 + over * .7, ey, ez)
                c, e = (b[0], rise + .06, 0), (a[0], rise + .06, 0)
                if sz < 0: a, b, c, e = b, a, e, c
                hs = [h for h in holes if h[3] == sz]
                m.tiles(a, b, c, e, roof, rng, holes=[h[:3] for h in hs])
                nrm = (0, math.cos(pitch), sz * math.sin(pitch))
                A_, U_, V_ = np.array(a), np.array(b) - a, np.array(e) - a; k = np.linalg.norm(V_) / np.linalg.norm(U_)          # sheathing under the tiles, all round any hole
                for (u0, v0, u1, v1) in ([(0, 0, 1, 1)] if not hs else [r_ for hu, hv, hr, _ in hs[:1] for r_ in ((0, 0, 1, hv - hr * 1.15), (0, hv + hr * 1.15, 1, 1), (0, hv - hr * 1.15, hu - hr * 1.2 * k, hv + hr * 1.15), (hu + hr * 1.2 * k, hv - hr * 1.15, 1, hv + hr * 1.15))]):
                    q = [A_ + U_ * u + V_ * v for u, v in ((u1, v0), (u0, v0), (u0, v1), (u1, v1))]; m.quad(q[1], q[0], q[3], q[2], np.asarray(rgb(roof)) * .7, WOOD, nrm); m.under(roof); q = [x_ - np.array(nrm) * .1 for x_ in q]
                    if not v0: e_ = [A_ + U_ * u + (0, .012, 0) for u in (u0, u1)]; f_ = (q[1], q[0]) if np.dot(q[0] - q[1], U_) > 0 else (q[0], q[1]); m.quad(e_[0], e_[1], f_[1], f_[0], WOODC, WOOD, (0, -1, 0), solid=False)          # and shut behind the board along the eave
                    if inside: boards(m, *q, max(2, round(12 * (v1 - v0))), rng, back=.044)
                    else: m.quad(*q, WOODC, WOOD, -np.array(nrm), solid=False)
                k = int(L // .75)
                for i in range(k + 1):              # rafters show at the eaves, and through the holes
                    rx = min(max(-L / 2 + i * L / k, .2 - L / 2), L / 2 - .2)          # the first and last stand in the gables, not half out of them
                    if inside == 'bakery' and sz < 0 and FLUE[0] - .47 < rx < FLUE[0]: rx = FLUE[0] - .48          # clear of the flue
                    up_ = lambda t: ey + (rise + .06 - ey) * t - .13 / math.cos(pitch); p0, p1 = np.array((rx, up_(.015), ez * .985)), np.array((rx, up_(1), 0))          # a hand of each below the boards it carries
                    mid = (p0 + p1) / 2
                    with m.at(mid, pitch=math.degrees(pitch) * sz): m.box((.1, .14, np.linalg.norm(p1 - p0)), WOODD, WOOD, .015, solid=False)
                m.box((L + over * 1.4, .13, .05), WOODD, WOOD, .015, pos=(0, ey + .005, ez), solid=False)          # its top under the tiles, not through them
                for sx in (-1, 1):                       # a board closes the edge under the tiles
                    p0, p1 = np.array((0, ey - .035, ez)), np.array((0, rise + .025, 0)); mid = (p0 + p1) / 2
                    with m.at((sx * (L / 2 + over * .7 - .005), mid[1], mid[2]), pitch=math.degrees(pitch) * sz): m.box((.045, .20, np.linalg.norm(p1 - p0) + .04), WOODD, WOOD, .012, solid=False)
            for sz in (-1, 1):                               # bedded in lime along both sides, or you see in under them between the tiles
                q = np.linspace(-L / 2 - over * .7 + .01, L / 2 + over * .7 - .01, max(2, round(L / .8)) + 1); low, top_ = (rise + .03 - .150 * math.tan(pitch), sz * .150), (rise + .085, sz * .128)
                for x0_, x1_ in zip(q, q[1:]): m.quad((x0_, *low), (x1_, *low), (x1_, *top_), (x0_, *top_), '#a99c86', PLASTER, tuple(norm(np.array((0, .3, sz)))), solid=False)
            m.barrels((-L / 2 - over * .7 - .05, rise + .05, 0), (L / 2 + over * .7 + .05, rise + .05, 0), np.array((0, 0, 1.)), np.array((0, 1., 0)), roof, np.random.default_rng(int(L * 997 + H * 31)), .165, .42, (-14, 194))
            if chimney:
                cx = L * .28 * (1 if rng.random() < .5 else -1)
                if inside: s_ = -1 if any(h[0] > .5 for h in holes if h[3] == 1) else 1; cx = s_ * (L / 2 - T - .345)          # against the gable, where something can hold it up
                cz = D * .16
                if inside == 'bakery': cx, cz = FLUE          # over its oven
                if inside == 'blue': cz = -cz                 # and over its stove
                cold = inside in ('apothecary', 'mill')          # the stair is where a hearth would be, so there is none
                if cold: pr.chimney(Mesh(), wall, STN, math.tan(pitch), rng)
                else:
                  with m.at((cx, rise + .11 - abs(cz) * math.tan(pitch), cz), yaw=0 if cz > 0 else 180): pr.chimney(m, wall, STN, math.tan(pitch), rng); MARKS.setdefault('perches', []).append([*map(float, m.point((0, 1.807, .27)))])
                if inside and inside != 'bakery' and not cold:                               # and what holds it: brick stepped out of the wall
                    with m.at((s_ * (L / 2 - T), rise + .11 - D * .16 * math.tan(pitch) - 1.0, cz)):
                        for k in range(6):
                            out = .70 - k * .115; n_ = max(1, round(out / .23))
                            for i in range(n_):
                                for zz in (-1, 1): m.box((out / n_ - .006, .074, .275), pr.tint(rng2.choice(['#a8634a', '#b06a4c', '#98553f']), rng2, .8, 1.1), STONE, .008, pos=(-s_ * (i + .5) * out / n_, -.04 - k * .08, zz * .139), solid=False)
                            m.box((out - .012, .082, .54), '#8d7e6a', STONE, 0, pos=(-s_ * (out - .012) / 2, -.04 - k * .08, 0), solid=False)
        if balcony:
            with m.at((bal, sh - .02, d / 2)):
                B = 1.15 if seed == 23 else 1.25          # the next window's shutters have to open past it
                m.box((2 * B + .1, .14, 1.0), STN, STONE, pos=(0, 0, .5))
                for q in (-1, 1):
                    m.box((.16, .3, .6), STN2, STONE, pos=(q * (B - .3), -.2, .3), solid=False)
                for i in range(15): m.tube([((-1 + i / 7) * (B - .03), .06, .94), ((-1 + i / 7) * (B - .03), .95, .94)], .014, '#3a4147', METAL, 5, solid=False)
                for q in (-B, B): [m.tube([(q, .06, .10 + i * .168), (q, .95, .10 + i * .168)], .014, '#3a4147', METAL, 5, solid=False) for i in range(5)]
                m.tube([(-B, .97, 0), (-B, .97, .95), (B, .97, .95), (B, .97, 0)], .028, '#3a4147', METAL, 6, solid=False)
                m.box((2.5, .9, .03), '#3a4147', METAL, pos=(0, .5, 5000), solid=False) if False else None
        if sign:
            sx = (door - .5) * w + 1.5
            with m.at((sx, 2.87, d / 2)):
                with m.at((0, .10, 0), yaw=-90, scale=1.2): sign(m)
        a_, b_ = (w, d) if ridge == 'x' else (d, w); eave = [(s * q, H - .24, s * (b_ / 2 + .535)) if ridge == 'x' else (s * (b_ / 2 + .535), H - .24, -s * q) for s in (1, -1) for q in np.linspace(-a_ / 2, a_ / 2, 12)]          # from under the lowest tiles
        weeds(m, eave, rng, 36, (.3, 1.3), .03, hang=True)
        weeds(m, [(q, .05, d / 2 + .25) for q in np.linspace(-w / 2, w / 2, 20)] + [(w / 2 + .2, .05, q) for q in np.linspace(-d / 2, d / 2, 20)], rng, 60, (.25, .9), on=lambda p: p[1] + lies(*(w_ := np.array([m.point(q) for q in p.T]).T)[[0, 2]], False) - w_[1], keep=lambda q: (np.abs(q[:, 0]) > w / 2 + .02) | (np.abs(q[:, 2]) > d / 2 + .02))
    lean = rng.normal(0, .012, 2)
    def bend(p):
        q = p.copy(); hh = p[:, 1] - base
        w1 = (np.stack([fbm(p * .35 + 5, 2), fbm(p * .35 + 25, 2), fbm(p * .35 + 45, 2)], 1) - .5) * .22
        w1[:, 1] *= .6
        q += w1 * np.clip(hh / 1.5, 0, 1)[:, None]
        q[:, 0] += lean[0] * hh; q[:, 2] += lean[1] * hh
        return q
    m.refine(start, lambda k: {PLASTER: .6 if inside else 1.3, STONE: 1.4, WOOD: 2. if inside else None, PLAIN: 1. if inside else None}.get(int(k)), DARK); cling(m, start, fitted, bend)
    for k in old:
        for n, v in MARKS[k].items():
            if old[k].get(n) != v: v[:3] = map(float, bend(np.array([v[:3]]))[0])
    for i in range(c0, len(m.col)): m.col[i] = bend(m.col[i].reshape(-1, 3)).reshape(-1, 3, 3)


def cling(m, start, fitted, bend):
    """Bend a house, and see that what is screwed to its walls stays on them. Between two of its corners a bent wall is drawn straight, up to a centimetre off
    the true curve, and a street sign that follows the curve goes half under. So each corner of a fitting moves as the wall behind it does."""
    on = np.zeros(len(m.P), bool)
    for a, b in fitted: on[a:b] = True
    base = [i for i in range(start, len(m.P)) if not on[i] and len(m.P[i]) and int(m.K[i][0]) in (PLASTER, STONE, ASHLAR)]; n = [len(m.P[i]) for i in base]; A = np.concatenate([m.P[i] for i in base]); N = np.concatenate([m.N[i] for i in base]).mean(1)
    keep = (np.linalg.norm(np.cross(A[:, 1] - A[:, 0], A[:, 2] - A[:, 0]), axis=1) > .02) & (np.abs(N[:, 1]) < .3); A32 = A[keep].astype('f4'); s = rs.EmbreeScene(); TriangleMesh(s, A32)
    def behind(i):          # for each corner: which piece of wall, where on it, and how far
        p = m.P[i].reshape(-1, 3); best = np.full(len(p), .30); tri = np.full(len(p), -1); at = p.copy()
        for d in ((1, 0, 0), (-1, 0, 0), (0, 0, 1), (0, 0, -1)):
            h = s.run((p - np.array(d) * .002).astype('f4'), np.tile(np.array(d, 'f4'), (len(p), 1)), output=1); k = (h['primID'] >= 0) & (h['tfar'] < best); best[k], tri[k] = h['tfar'][k], h['primID'][k]; at[k] = p[k] + np.array(d) * (best[k] - .002)[:, None]
        return p, best, tri, at
    thin = [i for i in np.flatnonzero(on) if len(m.P[i]) and m.K[i][0] not in (WEED,)]; near = {i: behind(i)[1] for i in thin}
    for i in thin:
        if near[i].max() < .07: q = Mesh(); [getattr(q, k).append(getattr(m, k)[i]) for k in 'PNCKSG']; q.refine(0, lambda k: .30); [getattr(m, k).__setitem__(i, getattr(q, k)[0]) for k in 'PNCKSG']
    got = {i: behind(i) for i in thin}; firm = [(m.P[i], i, a, b) for w, j, e, a, b in STIFF if w is m and j >= start for i in range(j, e)]; m.warp(bend, start)
    for p, i, a, b in firm: t = np.clip((p[..., 1] - a[1]) / (b[1] - a[1]), 0, 1)[..., None]; q = bend(np.array([a, b])) - (a, b); m.P[i] = p + q[0] * (1 - t) + q[1] * t          # a shutter hangs from its hinges and stays flat: bent slat by slat, they part from its posts
    B = np.concatenate([m.P[i] for i in base])[keep]; A = A[keep]
    for i, (p, d, t, at) in got.items():
        ok = t >= 0
        if not ok.any(): continue
        a, b, c = A[t[ok]].transpose(1, 0, 2); n_ = np.cross(b - a, c - a); L = (n_ * n_).sum(1); q = at[ok]; v = np.clip((np.cross(c - a, q - a) * -n_).sum(1) / L, 0, 1); w = np.clip((np.cross(b - a, q - a) * n_).sum(1) / L, 0, 1); f = B[t[ok]]
        off = np.zeros((len(p), 3)); off[ok] = f[:, 0] * (1 - v - w)[:, None] + f[:, 1] * v[:, None] + f[:, 2] * w[:, None] - bend(q); off[~ok] = off[ok].mean(0); assert np.abs(off).max() < .06, (i, np.abs(off).max()); m.P[i] = m.P[i] + off.reshape(m.P[i].shape)


STIFF = []               # shutters: whose, which pieces, and the two ends of the hinge
WINS = {}                # of the house being built: where along each side the ground floor's windows are
MARKS = {'cupboards': [], 'finds': {}, 'lamps': [], 'rooms': {}, 'odds': {}}
LOOSE = {'plate': 'dish', 'tinplate': 'loaftin', 'balsam': 'balsam', 'mug': 'cup2'}          # what isn't fixed to the table: the game makes these, and you can have them


def mark(m, kind, name, p, yaw=0):
    q = m.point(p); R = m.stack[-1][0]
    MARKS[kind][name] = [*map(float, q), float(math.degrees(math.atan2(R[0, 2], R[2, 2])) + yaw)]


FLUE = 2.55, -2.565          # the bakery's, from its oven to its chimney


def rooms(m, w, d, n, sh, kind, rng):
    iw, idp = w / 2 - .4, d / 2 - .4
    H = n * sh
    f = lambda k, x, z, yaw=0, y=.03, **q: put(m, k, x, z, yaw, rng, y, **q)
    mark(m, 'rooms', kind, (0, 0, 0))
    if n > 1:      # an upstairs gallery across the back, with a stair up the side
        gz = min(.2, idp - 3.69)          # how far out the gallery comes: there has to be room to step off the stair
        m.box((w - .7, .16, idp + gz + .08), WOODC, WOOD, pos=(0, sh, -(idp - gz) / 2 - .06)); pr.drop(m); n_ = int((idp + gz) / .21)
        for i in range(n_): pr.plank(m, (w - .7, .045, (idp + gz + .04) / n_ - .004), WOODL, (0, sh + .0575, gz - .02 - (i + .5) * (idp + gz + .04) / n_), rng, .006, .03, solid=False)
        for i in range(1, n_): zj = gz - .02 - i * (idp + gz + .04) / n_; [m.quad((-w / 2 + .36, sh + .0575, zj - .006), (w / 2 - .36, sh + .0575, zj - .006), (w / 2 - .36, sh + .0575, zj + .006), (-w / 2 + .36, sh + .0575, zj + .006), '#1d140d', WOOD, (0, s_, 0), solid=False) for s_ in (-1, 1)]          # tongued: no light comes up between them
        for i in range(int((w - 1) // .8)):
            x = -iw + .4 + i * .8 + (.13 if kind == 'mill' and i == 4 else 0); z0 = -idp - .15 if not (kind == 'bakery' and abs(x - FLUE[0]) < .45) else -2.15
            m.box((.12, .20, gz - .04 - z0), WOODD, WOOD, .012, pos=(x, sh - .065, (gz - .04 + z0) / 2), solid=False, fine=True)
        if kind == 'bakery': m.box((1.72, .20, .12), WOODD, WOOD, .012, pos=(FLUE[0] + .15, sh - .067, -2.15), solid=False, fine=True)          # no timber in a flue: a short one goes across in front of it, from joist to joist
        # into the wall; in the mill one stands aside for the shaft
        m.box((w - .5, .34, .20), WOODD, WOOD, .014, pos=(0, sh - .12, gz - .02), solid=False, fine=True)          # it carries half the floor from wall to wall
        st, run = 14, .223; r14 = np.random.default_rng(14); h_ = (sh + .05) / (st + 1); top, bot = gz, gz + .1 + st * run * .92; x0 = iw - 1.04
        for i in range(st): pr.plank(m, (1.065, .040, run + .045), WOODL, (iw - .4775, .01 + (i + 1) * h_, gz + .1 + (st - i - .5) * run * .92), rng if i < 13 else r14, .007, .1, solid=False); m.box((1.065, h_ - .008, .030), WOODC, WOOD, 0, pos=(iw - .4775, .01 + (i + .5) * h_, gz + .1 + (st - i) * run * .92 - .03), solid=False)
        for x, e in ((x0 + .02, .05), (iw + .02, .062)): pr.beam(m, (x, -.10, bot + .02), (x, sh - .21, top + .10), e, .30, WOODC, rng)          # strings carry the treads, one of them against the wall
        m.col.append(np.array([[m.point(q) for q in t] for t in (((iw - 1.02, sh + .08, top), (iw, sh + .08, top), (iw, 0, bot)), ((iw - 1.02, sh + .08, top), (iw, 0, bot), (iw - 1.02, 0, bot)))]))
        def newel(x, y, z, h=1.08):
            with m.at((x, y, z)): m.box((.09, h, .09), WOODC, WOOD, .010, pos=(0, h / 2, 0), solid=False, fine=True); pr.turned(m, [(.027, h), (.0275, h + .006), (.036, h + .016), (.0435, h + .030), (.0465, h + .046), (.0455, h + .062), (.0405, h + .077), (.031, h + .089), (.017, h + .097), (0, h + .100)], WOODC, 24, solid=False, crease=70)
        def baluster(x, y, z, h):                    # square where it's let in, turned between: ring, vase, a long taper, ring
            with m.tag('spindle'), m.at((x, y, z)):
                a, b = .115, h - .125; q = lambda f: a + (b - a) * f
                for lo, hi in ((0, a), (b, h)): m.box((.030, hi - lo, .030), WOODC, WOOD, .003, pos=(0, (lo + hi) / 2, 0), solid=False, fine=True)
                pr.turned(m, [(.0145, a), (.0105, q(.020)), (.0105, q(.035)), (.0155, q(.052)), (.0155, q(.066)), (.0100, q(.085)), (.0150, q(.13)), (.0190, q(.19)), (.0205, q(.24)), (.0190, q(.30)), (.0150, q(.40)), (.0118, q(.55)), (.0100, q(.74)), (.0095, q(.88)), (.0150, q(.915)), (.0150, q(.932)), (.0105, q(.95)), (.0105, q(.975)), (.0145, b)], WOODC, 10, solid=False, crease=40)
        newel(x0 + .02, 0, bot + .09, 1.02); newel(x0 + .02, sh + .048, top, 1.112); newel(-iw + .05, sh + .048, top, 1.112); rail = lambda z: .93 + (sh + .09) * (bot + .09 - z) / (bot + .09 - top); pr.beam(m, (x0 + .02, rail(bot + .09), bot + .09), (x0 + .02, rail(top), top), .055, .055, WOODL, rng)
        for i in range(st - 1): z_ = gz + .1 + (st - i - .5) * run * .92; y_ = -.04 + (i + 1) * h_; baluster(x0 + .02, y_, z_, rail(z_) - y_ - .012)          # they stand on the string
        k = int((x0 + iw) / .16)
        for i in range(1, k): baluster(-iw + .05 + (x0 + iw - .05) * i / k, sh + .048, top, .952)
        m.box((x0 + iw - .05, .055, .075), WOODL, WOOD, .012, pos=((x0 - iw + .05) / 2, sh + 1.02, top), fine=True); m.box((x0 + iw, .9, .05), WOODL, WOOD, pos=((x0 - iw) / 2, sh + .55, top)); pr.drop(m)
    wall = lambda x, y, yaw=0, z=None: m.at((x, y, z) if z is not None else (x, y, -idp - .048), yaw=yaw)            # on the back wall, its face .35 in from the outside
    beamy = sh - .17
    def sit(fn, x, y, z, yaw=0, *a, **q):
        j = len(m.P)
        if fn == 'herbs' and y == beamy: k = min(max(round((x + iw - .4) / .8), 0), int((w - 1) // .8) - 1); x = -iw + .4 + k * .8 + float(np.clip(x + iw - .4 - k * .8, -.035, .035))          # from a joist, not from between two
        if fn in LOOSE:
            getattr(pr, fn)(Mesh(), rng, *a, **q); rng.uniform(.22, .42); k = 'cup' if q.get('c') else LOOSE[fn]; mark(m, 'odds', '%s~%s~%d' % (k, kind, len(MARKS['odds'])), (x, y, z), yaw); return
        with m.at((x, y, z), yaw=yaw), m.tag(fn): getattr(pr, fn)(m, rng, *a, **q)
        pr.weather(m, j, float(rng.uniform(.22, .42)))            # years at the bottom of a lake, though out of the sun
    if n > 1:
        with m.at((iw + .046, .03, gz + .55), yaw=-90), m.tag('nook'): pr.nook(m, rng, kind)          # what is kept under the stair
    if kind == 'bakery':
        f('counter', -.6, .5, color='#c08a4a', keeps='bread'); stand(m, 'bread_rack', -iw + .75, .03, -idp + .30, 0, rng); f('shelf', -iw + 2.25, -idp + .2, goods='bakery')
        stand(m, 'oven', iw - 1.55, .03, -idp + .72, 0, rng)
        for i in range(11):                                   # brick under its mouth, for what falls out
            for j in range(8):
                q = (j % 2) * .105; m.box((.204, .012, .099), pr.tint(['#a8634a', '#8f5a44', '#98553f'][int(rng.integers(3))], rng, .7, 1.0), STONE, .003, pos=(iw - 1.55 - 1.10 + q + i * .21, .038, -idp + 1.32 + j * .105), solid=False)
        for x, z, l in ((-iw + .32, -.62, 0), (-iw + .32, .06, 0), (-iw + .90, -.30, 0)): sit('sack', x, .03 if not l else .52, z, 40 * x, lying=l)
        f('barrel', -iw + .5, idp - .6, lid=True); mark(m, 'finds', 'bakery', (-.6 - .8, .995, .5)); stand(m, 'scales', .1, .996, .45, 0, rng)
        for x, z, l in ((-.80, .34, 0), (-.40, .30, 0), (-.50, .62, 1)): sit('tinplate', x, .997, z, 20 * x)
        with m.at((.55, .996, .5)): pr.basket(m, rng, .19, .13)
        for x in (-2.6, -1.8, 0): sit('herbs', x, beamy, -1.4)
        with m.at((0, sh + .08, 0)):                          # up here he slept against the warm chimney, and the flour kept to the far end
            f('bed', 1.22, -idp + 1.20, y=.002); q = H - sh - .08 + (idp + .4 - abs(FLUE[1])) * math.tan(math.radians(31)) + .02; m.box((.74, q, .52), '#cdbfa6', PLASTER, 0, pos=(FLUE[0], q / 2, FLUE[1]), fine=True); m.box((.80, .09, .58), '#b9aa92', PLASTER, .012, pos=(FLUE[0], .045, FLUE[1]), solid=False)          # the oven's flue goes on up, and keeps the loft dry
            stand(m, 'chair', .42, .002, -idp + .42, 8, rng); sit('candle', .36, .447, -idp + .40); sit('mug', .50, .462, -idp + .56)
            for x, y, z, l, a in ((-iw + .76, .070, -idp + .28, 1, 2), (-iw + .79, .070, -idp + .74, 1, -3), (-iw + 1.10, .002, -idp + .32, 0, 60), (-iw + 1.60, .002, -idp + .40, 0, 200)): sit('sack', x, y, z, a, lying=l)          # two down, one across them, two still to stack
            sit('sack', -iw + .77, .380, -idp + .51, 4, lying=1); pr.pallet(m, -iw + .45, .002, -idp + .50); f('crate', iw - .75, -idp + .5, y=.002, lid=True)
            t = np.linspace(0, 1, 25); A, B = np.array((-iw - .04, 2.08, -1.15)), np.array((FLUE[0] - .37, 2.14, FLUE[1] + .10)); cord = lambda t: A + (B - A) * np.asarray(t)[..., None] - np.array((0, .15, 0)) * np.sin(np.asarray(t) * math.pi)[..., None]          # where the cloths dry that the dough proved under
            m.tube(cord(t), .0055, '#a08a62', CLOTH, 5, solid=False); [pr.nail(m, tuple(p_), 0, s_, .010, pr.IRONB) for p_, s_ in ((A, 1), (B, -1))]; r5 = np.random.default_rng(55)
            for t_, c in ((.17, CREAM), (.36, CHALK), (.55, '#cdbb93')):
                with m.at(tuple(cord(t_)), yaw=math.degrees(math.atan2(-(B - A)[2], (B - A)[0])), roll=math.degrees(-math.atan(.15 * math.pi * math.cos(t_ * math.pi) / 6.4))): pr.garment(m, 'sheet', c, r5, .92)
            with m.at((-.15, .012, -idp + 2.15), yaw=-5): pr.rug(m, rng, 1.7, 1.15)
        with wall(1.22, sh + 1.85): pr.picture(m, rng, .46, .36, 'bread')
    elif kind == 'blue':
        f('table', -.5, .4, wood='pine'); f('chair', -.10, 1.34, 158); toppled(m, 'chair', 1.62, .03, .74, 152, rng, pitch=-90); m.box((1.15, .012, 1.30), pr.IRONB, METAL, .003, pos=(-iw + .62, .037, -d * .16 + .30), solid=False); f('stove', -iw + .45, -d * .16 + .30, 90, y=.043, back=.47); stand(m, 'dresser', 1.25, .03, -idp + .24, 0, rng)
        for x, z in ((-.85, .30), (-.5, .16)): sit('plate', x, .8258, z)
        sit('left', -.15, .8272, .60)
        sit('mug', -.62, .8275, .58, 40); sit('mug', -1.02, .8275, .52, 200, c='#3a5f73'); sit('candle', -.52, .8258, .40)
        with wall(-iw + 2.35, 1.55): pr.picture(m, rng, .55, .42, crooked=-8, wall='#cfdde0')
        with wall(-iw + 3.25, 1.62): pr.picture(m, rng, .36, .44, 'cat')
        with m.at((-.5, .034, .45)): pr.rug(m, rng, 2.6, 1.9)
        with wall(-iw + 3.05, 1.18): pr.pegs(m, rng, .9, 4)
        f('crate', -iw + .75, -idp + .42, lid=False, fill='plates')
        mark(m, 'finds', 'blue', (-.2, .823, .4))
        with m.at((0, sh + .08, 0)): f('bed', -iw + .75, -idp + 1.2, y=.002); f('crate', iw - 1.8, -idp + .5, y=.002, lid=True); mark(m, 'finds', 'blue_up', (iw - 1.8, .638, -idp + .5))
        with m.at((-.9, sh + .092, -idp + 1.35), yaw=4): pr.rug(m, rng, 1.7, 1.15)
        with m.at((.55, sh + .082, -idp + .82), scale=.75): pr.bed(m, np.random.default_rng(66), 'green', 2)          # the smaller one
        with m.at((.55, sh + 1.55, -idp - .048)): pr.picture(m, rng, .38, .48, 'flowers')
        lime = ROOMS['blue'][0]                              # what they took with them left its place: the looking-glass, and the wardrobe
        with m.at((-.95, sh + 1.62, -idp - .048)): pr.ghost(m, .25, .35, lime)
        with m.at((iw + .048, sh + .08 + .96, -1.75), yaw=-90): pr.ghost(m, .55, .96, lime)
        with m.at((1.02, .03, idp + .048), yaw=180): places.heights(m, rng)
        for s_, k in ((-1, 71), (1, 72)):
            with m.at((s_ * 2.25, 2.47, idp + .048), yaw=180): pr.curtain(m, np.random.default_rng(k), 1.05, 1.50, MUST)
        with m.at((iw - .55, sh + 1.63, -idp - .048)): pr.pegs(m, rng, .8, 4)
        with m.at((iw - .72, sh + 1.58, -idp + .085)): pr.coat(m, rng, '#8c4a38', .8, look='scarf')
    elif kind == 'school':
        for i in range(2):
            for j in range(2): stand(m, 'desk', -2.05 + i * 1.75, .03, .75 + j * 1.35, rng.normal(0, 3), rng)
        r8 = np.random.default_rng(88)
        for i in range(2): stand(m, 'desk', -2.05 + i * 1.75, .03, -.60, r8.normal(0, 3), r8)          # the front row
        for i, what in enumerate(('house', 'boat', 'bus', 'cat', 'tree', 'fish', 'family', 'church')):
            with wall(1.32 + i % 3 * .385 + r8.normal(0, .012), 1.83 - i // 3 * .285 + r8.normal(0, .010)): places.drawing(m, r8, what)
        with wall(-.6, 1.62): pr.blackboard(m, rng)
        with wall(-iw + .95, 1.0, z=.0) if False else m.at((iw + .046, 2.15, -1.7), yaw=-90): pr.wallmap(m, rng)
        f('shelf', iw - .85, -idp + .2, books=.95); sit('globe', .24, .995, -idp + 1.11, 20)
        for j in range(3):
            with m.at((-1.25 + j * .004, .995 + j * .037, -idp + 1.2), yaw=8 - j * 9): pr.bookflat(m, rng, .23 - j * .01, .034, .16)
        clear = [c for c in np.arange(-idp + .75, idp - .74, .05) if all(b < c - .78 or a > c + .78 for a, b in WINS.get(3, ()))]; at = min(clear, key=lambda c: abs(c - .15)) if clear else None; print('pegs at', at, WINS)
        with m.at((-iw - .048, 1.45, at), yaw=90): pr.pegs(m, rng, 1.3, 5)          # on the wall between the windows
        for z, k in ((at - .53, 'buckle'), (at + .25, 'blue')):
            with m.at((-iw + .05, 1.47, z), yaw=90): pr.satchel(m, rng, look=k)
        f('counter', -.6, -idp + 1.2, color=pr.OAK, keeps='books'); mark(m, 'finds', 'school', (-.6, .995, -idp + 1.2))
        m.box((1.10, .012, 1.15), pr.IRONB, METAL, .003, pos=(-iw + .60, .037, 1.58), solid=False)
        with m.at((-iw + .45, .043, 1.58), yaw=90), m.tag('stove'): furniture(m, 'stove', np.random.default_rng(31), back=.47)          # under its chimney
        with m.at((0, sh + .08, 0)):                         # the teacher lived over the shop
            f('bed', -iw + .7, -idp + 1.2, y=.002); f('table', .5, -idp + .67, y=.002); stand(m, 'chair', .5, .002, -idp + 1.36, 176, rng); sit('candle', .95, .8035, -idp + .5); sit('globe', .0, .8035, -idp + .5, 40)
            for j in range(4):
                with m.at((.42 + j * .006, .8055 + j * .036, -idp + .62), yaw=14 - j * 11): pr.bookflat(m, rng, .23 - j * .01, .034, .16)
            f('shelf', -iw + 2.4, -idp + .2, y=.002, books=.95); f('shelf', iw - 1.0, -idp + .2, y=.002, books=.8); f('crate', iw - 2.2, -idp + .45, y=.002, lid=False)
            with m.at((-iw + 1.9, .012, -idp + 1.9), yaw=3): pr.rug(m, rng, 1.8, 1.2)
        with wall(.5, sh + 1.95): pr.picture(m, rng, .62, .46, 'boat')
    elif kind == 'apothecary':
        f('counter', 0, .3, color=GREEN); r6 = np.random.default_rng(606)
        for x in [(a + b) / 2 for a, b in WINS.get(0, ())]:   # and where you waited to be seen to
            with m.at((x, .945, idp + .048), yaw=180): places.globes(m, r6, 1.0, ('#a8402f', '#2f7d5a') if x < 0 else ('#2f5f9a', '#c98a2a'))
        with m.at((-iw + .36, .03, 1.05), yaw=90), m.tag('pew'): pr.pew(m, r6, 1.5)
        with m.at((.35, .034, 1.75), yaw=2): pr.rug(m, r6, 2.0, 1.2)
        for q, k in ((-iw + .80, 'balsam'), (-iw + 2.40, 'jars'), (-iw + 4.0, 'balsam'), (-iw + 5.6, 'drugs')): f('shelf', q, -idp + .235, goods=k)
        with m.at((-iw + 5.6, .03, -idp + .80), pitch=-9, yaw=0): pr.ladder(m, rng, 2.5)
        for x in np.arange(-iw + .4, iw - 1.7, .8): [sit('herbs', x + rng.normal(0, .05), y, z) for y, z in ((sh - .29, gz - .02), (beamy, -1.25)) if rng.random() < .7]
        sit('mortar', .15, .994, .28)
        for x in (-1.1, -.98, .95, 1.1): sit('balsam', x, .998, .2 + .1 * math.sin(x * 9), 0, 1.3, look=2)
        mark(m, 'finds', 'apothecary', (.7, .995, .3)); stand(m, 'scales', -.75, 1.001, .3, 0, rng); toppled(m, 'barrel', -iw + .42, .03, idp - 1.25, 95, rng, roll=90, lid=False, foot=True)
        with m.at((0, sh + .08, 0)):                         # drying loft
            f('bed', -iw + .7, -idp + 1.2, y=.002); f('table', .3, -idp + .62, y=.002); sit('mortar', .75, .8035, -idp + .55, 30); f('shelf', 2.0, -idp + .25, y=-.018, goods='drugs'); f('barrel', iw - .6, -idp + .6, y=.002); stand(m, 'chair', .3, .002, -idp + 1.34, 170, rng)
            for x in (-.25, -.12, .05, .22, .38): sit('balsam', x, .8035, -idp + .52 + .07 * math.sin(x * 20), 0, 1.2, look=2)
            for z in (-.75, -1.65):
                q = np.linspace(0, 1, 21); y = 2.12 - .16 * np.sin(q * np.pi); m.tube(np.stack([-iw - .055 + q * (iw * 2 + .11), y, np.full(21, z)], 1), .006, '#a08a62', CLOTH, 5, solid=False)
                for t in np.arange(.08, .95, .075):
                    if rng.random() < .8: sit('herbs', -iw + .05 + t * (iw * 2 - .1), 2.12 - .16 * math.sin(t * math.pi) + .01, z, rng.uniform(0, 180))
        with wall(-iw + 2.1, sh + 1.7): pr.picture(m, rng, .40, .50, 'elder')
    elif kind == 'mill':
        pr.beam(m, (-.6, H - .19, -d / 2 + .15), (-.6, H - .19, d / 2 - .15), .26, .24, WOODD, rng)          # what the top of the great shaft turns in
        with m.at((-.6, 0, -.6)):
            pr.millstones(m, rng); m.tube([(0, .9, 0), (0, H - .3, 0)], .13, WOODC, WOOD, 14)
            for y0, y1 in ((.955, 1.005), (1.250, 1.300)): m.lathe([(.13, y0), (.24, y0), (.24, y1), (.13, y1)], WOODL, WOOD, 20, solid=False)          # the little wheel on the stones' own shaft: ten staves between two boards
            for i in range(10): a = i * math.pi / 5; m.tube([(.20 * math.cos(a), 1.0, .20 * math.sin(a)), (.20 * math.cos(a), 1.255, .20 * math.sin(a))], .024, WOODC, WOOD, 7, solid=False)
            pr.hopper(m, rng, horse=True)
            with m.at((.80, 0, 0), yaw=90):                         # the little one it turns, on a shaft from the water wheel
                m.tube([(0, 1.86, -.50), (0, 1.86, 4.3)], .10, WOODC, WOOD, 12, solid=False); [m.lathe([(.10, 0), (.13, 0), (.13, .08), (.10, .08)], pr.IRONB, METAL, 12, solid=False) for _ in ()]
                for z_ in (.45, 1.9, 3.72):
                    with m.at((0, 1.86, z_), pitch=90): m.lathe([(.10, 0), (.122, 0), (.122, .07), (.10, .07)], pr.IRONB, METAL, 14, solid=False)
                m.box((.62, .62, .06), STN, STONE, .014, pos=(0, 1.86, 3.885), solid=False, fine=True)                # and what it goes out through
                with m.at((0, 1.86, 3.855), pitch=-90): m.lathe([(.105, .05), (.125, .055), (.135, .022), (.205, .018), (.212, 0)][::-1], pr.IRONB, METAL, 26, solid=False); [m.ball(.013, pr.IRONL, METAL, (.175 * math.cos(q), .020, .175 * math.sin(q)), .6, 7, 4, solid=False) for q in np.linspace(0, 2 * math.pi, 9)[:-1]]
                for s_ in (-1, 1): pr.beam(m, (s_ * .17, 0, .62), (s_ * .17, 2.02, .62), .12, .14, WOODD, rng)          # what the shaft runs in
                pr.beam(m, (-.26, 1.69, .62), (.26, 1.69, .62), .14, .12, WOODD, rng)
               
                with m.at((0, 1.86, -.46), pitch=90):         # and the great one that turns it, on the shaft from the water wheel: nearly four turns of the stones to one of that
                    m.lathe([(.66, 0), (.81, 0), (.81, .12), (.66, .12), (.66, 0)], WOODL, WOOD, 48, solid=False)
                    for i in range(37):                   # as far apart as the staves they drive, and one of those between two
                        with m.at(yaw=(i + .5) * 360 / 37 + 90): m.box((.10, .26, .055), WOODD, WOOD, .010, pos=(.74, -.045, 0), solid=False, fine=True)
                    for i in range(4):
                        with m.at(yaw=i * 45 + 20): m.box((1.42, .09, .11), WOODC, WOOD, .012, pos=(0, .06, 0), solid=False, fine=True)
                    m.lathe([(.10, -.03), (.17, -.02), (.17, .15), (.10, .16)], pr.IRONB, METAL, 16, solid=False)
        for x, z, l in ((iw - 1.9, -idp + .32, 0), (iw - 2.5, -idp + .32, 0), (iw - 2.2, -idp + .86, 0), (-iw + .32, -.45, 0), (-iw + .32, -1.05, 0), (-iw + .88, -.78, 0)): sit('sack', x, .03, z, 70 * x + z * 40, lying=l)
        toppled(m, 'barrel', -iw + .80, .03, -idp + .75, 60, rng, roll=90, lid=True, foot=True)
        for q in ((-iw + .5, idp - .5), (-iw + 1.2, idp - .5), (-iw + .5, idp - 1.2)): f('barrel', *q)
        stand(m, 'watch', 2.25, .03, 3.2, 0, rng)          # whoever watched the water rise, at the window on the quay
        f('crate', iw - .6, -idp + .5); mark(m, 'finds', 'mill', (-1.07, .033, idp - .69), 20)          # with his back to the open door, as he has had it for forty years

        with m.at((0, sh + .08, 0)):                         # where the grain waited
            pr.pallet(m, -iw + .45, .002, -idp + .50)
            for i, (x, z, y, l) in enumerate(((-iw + .78, -idp + .28, .068, 1), (-iw + 1.12, -idp + .34, 0, 0), (-iw + 1.62, -idp + .36, 0, 0), (-iw + .76, -idp + .74, .068, 1), (iw - .5, -idp + .4, 0, 0), (-iw + .78, -idp + .51, .378, 1))): sit('sack', x, .002 + y, z, i * 47 if not l else i * 3 - 7, lying=l)
            with m.at((-2.2, 0, -1.42), scale=1.7): pr.hopper(m, np.random.default_rng(17))          # the bin: what is tipped in here runs down to the stones by itself
            with m.at((iw - 1.6, .0, -idp + .10), pitch=-3): pr.ladder(m, rng, 2.3)
            with wall(0, 1.32): places.tallies(m, np.random.default_rng(18), ((-.62, .25, 20), (-.60, .02, 25), (.62, .13, 15), (.60, -.12, 8)))
        places.chute(m, np.random.default_rng(19), (-2.2, sh + .08 + .50, -.66), (-1.40, 2.32, -.62), sh + .08)
        places.hoist(m, np.random.default_rng(20), (-.6, H - 1.55, -.6), (1.5, H - .07, 1.6), sh - .20, (1.9, sh + 1.05, gz))

def toppled(m, k, x, y, z, yaw, rng, pitch=0, roll=0, **q):
    """The lake took it up and set it down again on its side."""
    j, c = len(m.P), len(m.col)
    with m.at((x, y, z), yaw=yaw), m.at(pitch=pitch, roll=roll): furniture(m, k, rng, **q)
    up = m.point((x, y, z))[1] + .001 - min(p[..., 1].min() for p in m.P[j:])
    for L, a in ((m.P, j), (m.col, c)):
        for i in range(a, len(L)): L[i] = np.asarray(L[i]) + (0, up, 0)


def put(m, k, x, z, yaw, rng, y=.03, **q):
    with m.at((x, y, z), yaw=yaw + rng.normal(0, 2) * (.3 if k == 'shelf' else 1)): furniture(m, k, rng, **q)


def sign_bread(m):
    with m.tag('sign'): pr.shop_sign(m, 'pretzel', '#6d3527', np.random.default_rng(3))
def sign_mortar(m):
    with m.tag('sign'): pr.shop_sign(m, 'mortar', GREEN, np.random.default_rng(4))


def bandstand(m, x, y, z, rng):
    with m.at((x, y, z), yaw=22.5):
        R = 3.1
        P = lambda r, i, h: (r * math.cos(math.radians(45 * i)), h, r * math.sin(math.radians(45 * i)))
        pr.bandstand_base(m, rng, R); pr.bandstand_roof(m, rng, R)
        for i in range(8):
            p, q = np.array(P(R - .1, i, .82)), np.array(P(R - .1, i + 1, .82))
            with m.at(p):
                m.lathe([(.135, 0), (.135, .10), (.122, .115), (.122, .15), (.095, .175), (.082, .22), (.090, .235), (.090, .255), (.074, .275), (.064, .60), (.076, .612), (.076, .632), (.062, .646), (.052, 2.22), (.066, 2.236), (.066, 2.262), (.052, 2.28), (.056, 2.36), (.092, 2.46), (.108, 2.50), (.108, 2.56), (.05, 2.57), (.05, 2.7)], '#4f7f7a', METAL, 22)
                for s in (-1, 1):                    # scrolled brackets under the eaves
                    d = norm((q if s > 0 else np.array(P(R - .1, i - 1, .82))) - p)
                    m.tube([d * .05 + (0, 1.95, 0), d * .16 + (0, 2.25, 0), d * .42 + (0, 2.45, 0), d * .75 + (0, 2.55, 0)], .022, '#4f7f7a', METAL, 5, solid=False)
                    m.tube([d * (.3 + .13 * math.cos(t)) + (0, 2.3 + .13 * math.sin(t), 0) for t in np.linspace(0, 6.28, 11)], .014, '#4f7f7a', METAL, 4, solid=False)
            d = q - p; mid = (p + q) / 2
            with m.at((mid[0], 0, mid[2]), yaw=-math.degrees(math.atan2(d[2], d[0]))):
                L = np.linalg.norm(d); m.box((L, .26, .09), '#4f7f7a', METAL, .015, pos=(0, 3.46, 0), solid=False); m.box((L + .1, .06, .16), CHALK, METAL, .012, pos=(0, 3.32, 0), solid=False)
                if i != 1:                            # where the steps come up
                    m.box((L, .035, .085), '#4f7f7a', METAL, .012, pos=(0, 1.79, 0)); m.box((L, .03, .045), '#4f7f7a', METAL, .010, pos=(0, 1.755, 0), solid=False); m.box((L, .035, .045), '#4f7f7a', METAL, .010, pos=(0, 1.10, 0), solid=False)
                    for j in range(11):                       # cast balusters: a collar, a swelling, a collar
                        x_ = -L / 2 + (j + .5) * L / 11
                        with m.at((x_, 1.10, 0)): m.lathe([(.009, 0), (.009, .22), (.016, .228), (.016, .240), (.010, .25), (.021, .32), (.010, .39), (.016, .40), (.016, .412), (.009, .42), (.009, .64)], '#4f7f7a', METAL, 8, solid=False)
                    for j in range(10):                       # and a ring between each pair
                        x_ = -L / 2 + (j + 1) * L / 11; m.tube([(x_ + .052 * math.cos(t), 1.692 + .052 * math.sin(t), 0) for t in np.linspace(0, 6.2832, 13)], .0065, '#4f7f7a', METAL, 5, solid=False)
        with m.at((0, 0, 0), yaw=22.5):
            for i in range(4): m.box((1.7, .158, .40), pr.tint(STN if i % 2 else CREAM, rng), STONE, .022, pos=(0, .083 + i * .1625, R + 1.02 - i * .30), solid=False, fine=True)
            for i in range(1, 4):                            # each tread bedded on courses that go down to the ground
                for k in range(i):
                    for g in ((-.41, .41) if (i + k) % 2 else (-.55, 0, .55)): m.box((.815 if (i + k) % 2 else .545, .160, .34), pr.tint(STN2, rng, .86, 1.04), STONE, .014, pos=(g, .081 + k * .1625, R + 1.02 - i * .30 - .005), solid=False, fine=True)
        m.col.append(np.array([[m.point(rot(22.5) @ np.array(q)) for q in t] for t in (((-.9, 0, R + 1.5), (.9, 0, R + 1.5), (.9, .82, R)), ((-.9, 0, R + 1.5), (.9, .82, R), (-.9, .82, R)))]))
        for i, a in enumerate((100, 160, 250)):
            with m.at((1.5 * math.cos(math.radians(a)), .811 + (.225 if i == 1 else 0), 1.5 * math.sin(math.radians(a))), yaw=90 - a + 180, roll=0 if i != 1 else 88): furniture(m, 'chair', rng)
        mark(m, 'finds', 'bandstand', (.3, .813, -.4))
        weeds(m, [P(R + .56, i + j / 6 * 0, 3.32) for i in range(8) for j in range(6)], rng, 46, (.3, 1.1), .045, hang=True)


def dead_tree(m, x, y, z, s=1.0, seed=0, color='#8d7d6c', weedy=True, reach=1.0, land=False):
    rng = np.random.default_rng(seed)
    with m.at((x, y, z)):
        tips = pr.tree(m, rng, s, color, reach=reach, land=(lambda u, v: (lies(x + np.asarray(u) * s, z + np.asarray(v) * s) - y) / s) if land else lambda u, v: 0 * u)
        if weedy: weeds(m, [np.asarray(t) * s for t in tips], rng, 420, (.3 * s, 1.5 * s), .032, hang=True)


# ------------------------------------------------------------------ chunks ---
def axis(lo, hi, far0, far1, fine=None):
    a = list(np.arange(lo, hi + .01, 1.0)); s = 1.0; v = lo; out = []
    while fine is not None and v > fine: v -= 2.0; out.append(v)
    while v > far0: s *= 1.10; v -= s; out.append(v)
    out = out[::-1] + a; s, v = 1.0, hi
    while v < far1: s *= 1.10; v += s; out.append(v)
    return np.array(out)


LAND = axis(-60, 60, -430, 430), axis(-62, 64, -170, 420, -124)


def swell(x, z):
    """No street is quite level."""
    k = (np.abs(x) < 60) & (z < 52) & (z > -60); return np.where(k, (fbm(np.stack([x, x * 0, z], -1) * .5) - .5) * .07 * smooth(8, 13, np.hypot(x - 2, z - 1)) * smooth(0, 2, np.abs(z - 15)) * (1 - (np.abs(x - 14.2) < 3.5) * (1 - np.minimum(smooth(1, 3, np.abs(z + 24)), smooth(1, 3, np.abs(z - 35))))), 0)          # and level where there are stairs


def lies(x, z, bare=True):
    """How high the ground is as it's drawn, between the points of its net."""
    X, Z = LAND; i = np.clip(np.searchsorted(X, x) - 1, 0, len(X) - 2); j = np.clip(np.searchsorted(Z, z) - 1, 0, len(Z) - 2); u = (x - X[i]) / (X[i + 1] - X[i]); v = (z - Z[j]) / (Z[j + 1] - Z[j])
    height_ = height if bare else lambda x, z: height(x, z) + swell(x, z)
    return (height_(X[i], Z[j]) * (1 - u) + height_(X[i + 1], Z[j]) * u) * (1 - v) + (height_(X[i], Z[j + 1]) * (1 - u) + height_(X[i + 1], Z[j + 1]) * u) * v


def ground():
    m = Mesh(); X, Z = LAND
    def f(u, v):
        x = X[np.round(u * (len(X) - 1)).astype(int)]; z = Z[np.round(v * (len(Z) - 1)).astype(int)]
        y = height(x, z)
        return np.stack([x, y + swell(x, z), z], -1)
    def col(V):
        x, y, z = V[..., 0], V[..., 1], V[..., 2]
        n = fbm(np.stack([x * .09, y * .1, z * .09], -1))[..., None]; n2 = fbm(np.stack([x * .4, y * .1 + 9, z * .4], -1))[..., None]
        silt = rgb('#9a8b69') * (.75 + .5 * n) ; green = rgb('#5f7a4c') * (.7 + .6 * n2)
        c = silt + (green - silt) * np.clip((n2 - .47) * 6, 0, 1) * .75
        grass = rgb('#8c8a48') * (.8 + .4 * n2) + rgb('#c08a4e') * np.clip((n - .5) * 3, 0, .5)
        c = c + (grass - c) * smooth(.3, 1.6, y)[..., None]
        beach = rgb('#b8a57e'); c = c + (beach - c) * (np.exp(-((y - .1) / .8) ** 2) * .7)[..., None]
        st = (paved(x, z) * level(x, z))[..., None]
        return c + (rgb('#a99a83') * (.8 + .4 * n2) - c) * st
    # grid flips handedness (x, z), so face it up
    m.grid(f, len(X) - 1, len(Z) - 1, col, GROUND)
    m.N[0] = m.N[0] * np.sign(m.N[0][..., 1:2]); t = m.P[0]; e = norm(np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])); e *= np.sign(e[:, 1:2])
    sharp = (e[:, None, 1] > .93) & (m.N[0][..., 1] < .88); m.N[0] = np.where(sharp[..., None], e[:, None], m.N[0])          # level ground stays level up to where a terrace drops away
    underlaid(m, 0)
    # collision only near the town
    c = m.col[0]; mid = c.mean(1); m.col = [c[(np.abs(mid[:, 0]) < 95) & (mid[:, 2] < 90) & (mid[:, 2] > -125)]]
    rng = np.random.default_rng(3)
    # weed beds and stones on the silt
    p = np.stack([rng.uniform(-75, 75, 5200), np.zeros(5200), rng.uniform(-80, 82, 5200)], 1)
    keep = (paved(p[:, 0], p[:, 2]) < .1) & (fbm(p * .11 + 4) > .5); p = p[keep]; p[:, 1] = height(p[:, 0], p[:, 2]); indoors = lambda q: np.any([(np.abs(q[:, 0] - x) < u + .5) & (np.abs(q[:, 2] - z) < v + .5) for x, z, u, v in HALLS], 0); p = p[~indoors(p)]
    foot = lambda p: lies(p[0], p[2], False); weeds(m, p[p[:, 1] < -1], rng, 9000, (.3, 1.1), .035, on=foot, keep=lambda q: ~indoors(q))
    # and where the current left it in the town: along walls, in corners, over the drifts
    q = []
    for zc, w in ((-22.4, .8), (15.4, .8), (18.6, .8), (34.6, .8), (37.4, .8), (49.4, .8), (-10.6, 1.0), (-46.6, .8), (-37.4, .8), (27.2, .8)):
        n = 70; a = rng.uniform(-35, 43, n); q.append(np.stack([a, a * 0, zc + rng.normal(0, w * .5, n)], 1))
    for xc in (-45.4, -36.8): n = 60; a = rng.uniform(-48, 48, n); q.append(np.stack([xc + rng.normal(0, .4, n), a * 0, a], 1))
    a = rng.uniform((-36, 0, -22), (43, 0, 50), (900, 3)); q.append(a[(paved(a[:, 0], a[:, 2]) < .35)])
    q = np.concatenate(q); q = q[(np.abs(q[:, 0] - 14.2) > 3)]; q = q[~indoors(q)]          # and none up through anybody's floor
    q[:, 1] = height(q[:, 0], q[:, 2]) - .03
    weeds(m, q, rng, 9500, (.25, 1.0), .034, on=foot, keep=lambda q: ~indoors(q))
    tracks(m, np.random.default_rng(12)); silted(m, np.random.default_rng(31), col)
    for i in range(170):
        x, z = rng.uniform(-110, 110), rng.uniform(-100, 110)
        if paved(x, z) > .05 or (-60 < x < 46 and -60 < z < 50): continue
        s = rng.uniform(.3, 1.6) * (1.6 if rng.random() < .1 else 1)
        i0 = len(m.P); sunk = s * rng.uniform(.08, .30)
        if abs(x + 41) < 2.5 + s and 50 < z < 100 or abs(x - 51) < 6 and -27 < z < 38: continue          # nobody left one on the road, nor in a bank
        rock(m, x, float(lies(x, z)) - sunk, z, s, i)
        if s > .6: m.tags.append(('shades', i0, len(m.P)))
    return m


def silted(m, rng, col):
    """What the lake laid down against everything that stood in its way: a low bank along the foot of a wall, deep here and gone there, with what else had settled in it."""
    doors = [(8.95, -17.6), (-9.6, -14.4)]          # church and tower
    for h in sum(plots().values(), []): a, q = math.radians(h['yaw']), (h.get('door', .5) - .5) * h['w']; doors.append((h['x'] + q * math.cos(a) + h['d'] / 2 * math.sin(a), h['z'] - q * math.sin(a) + h['d'] / 2 * math.cos(a)))
    runs = []; lots = [(h['x'], h['z'], *((h['w'], h['d']) if h['yaw'] % 180 == 0 else (h['d'], h['w']))) for r in plots().values() for h in r]; lots = [(x, z, w / 2, d / 2) for x, z, w, d in lots]
    for x, z, w, d in lots + [(1.2, -17.6, 7.75, 4.5), (-9.6, -17.2, 2.8, 2.8)]:          # once round, the corners turned in steps
        c = [(1, 1), (-1, 1), (-1, -1), (1, -1)]; p, o = [], []
        for i in range(4):
            a, b = np.array(c[i], float), np.array(c[(i + 1) % 4], float); n = (a + b) / 2; n0 = (np.array(c[i - 1], float) + a) / 2; a, b = a * (w, d), b * (w, d)
            for t in (.2, .4, .6, .8): p.append(a); o.append(n0 * math.cos(t * math.pi / 2) + n * math.sin(t * math.pi / 2))
            k = int(np.linalg.norm(b - a) / .19); p.extend(a + (b - a) * j / k for j in range(k + 1)); o.extend([n] * (k + 1))
        runs.append((np.array(p) + (x, z), np.array(o), (x, z, w, d)))
    for a, b in ((-35.8, 11.8), (16.6, 44.)): x = np.arange(a, b, .19); runs.append((np.stack([x, x * 0 - 22.88], 1), np.tile([0., 1.], (len(x), 1)), None))
    for p, o, own in runs:
        s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; at = np.stack([p[:, 0], p[:, 0] * 0 + rng.uniform(0, 90), p[:, 1]], -1)
        deep = np.clip((fbm(at * .42) - .40) * 5.5, 0, 1) * (.62 + .6 * noise(at * 1.9)); wide = .12 + .62 * deep + .16 * (noise(at * 3.1 + 5) - .3) + .10 * (noise(at * 7. + 9) - .5)
        clear = np.ones(len(p), bool)
        for q in lots:
            if q[:2] != (own or (0, 0))[:2]: clear &= (np.abs(p[:, 0] - q[0]) > q[2] + .05) | (np.abs(p[:, 1] - q[1]) > q[3] + .05)
        for what, x, z, *_ in underfoot.PLACES: clear &= np.hypot(p[:, 0] - x, p[:, 1] - z) > {'tilefall': 1.35, 'grating': .55}.get(what.__name__, .8)          # nothing thin is to be drowned in it
        for x, z in doors: clear &= np.hypot(p[:, 0] - x, p[:, 1] - z) > 1.3
        for z, *_ in STEPS: clear &= (p[:, 1] < z - .95) | (p[:, 1] > z + .3)          # nor over the kerb of a terrace
        for x, z, a, b in lots:                      # between two houses each bank has its own half
            if own and (x, z) != own[:2]: q = p + o * .5; wide = np.where((np.abs(q[:, 0] + o[:, 0] * .9 - x) < a) & (np.abs(q[:, 1] + o[:, 1] * .9 - z) < b), np.minimum(wide, .28), wide)
        on = (deep > .05) & clear & (np.maximum(np.abs(p[:, 0] - 14.2) < 2.6, 0) == 0); e = np.flatnonzero(np.diff(np.r_[0, on, 0]))
        for a, b in zip(e[::2], e[1::2]):
            if b - a < 5: continue
            i = np.arange(a, b); end = np.minimum(1, np.minimum(i - a, b - 1 - i) / 4.) ** .7; h = .150 * deep[i] * end; w = (.17 + wide[i].clip(.03)) * end + .10
            Q = np.array([0, .30, .52, .74, 1.]); rise = np.array([1.05, .86, .42, .13, 0])          # as mud lies: hollow towards its foot
            def f(u, v):
                k = np.round(u * (len(i) - 1)).astype(int); q = np.round(v * 4).astype(int); g = p[i][k] + o[i][k] * np.where(q == 0, -.10, w[k] * Q[q] + .03)[..., None]; r = p[i][k] + o[i][k] * np.where(q == 0, .03, w[k] * Q[q] + .03)[..., None]; y = lies(r[..., 0], r[..., 1], False)          # and well in under the wall, at the height it met it, or the foot of it is thought to be the old ground
                return np.stack([g[..., 0], y + h[k] * rise[q] * (.80 + .4 * noise(np.stack([g[..., 0] * 9, q * 1., g[..., 1] * 9], -1))) + np.where(q == 4, -.006, .002), g[..., 1]], -1)
            j = len(m.P); m.grid(f, len(i) - 1, 4, lambda V: col(V), GROUND, solid=False); underlaid(m); q_ = np.linalg.norm(m.P[-1][..., None, [0, 2]] - p[i][None, None], axis=-1).min(-1); k_ = np.abs(m.P[-1][..., None, [0, 2]] - p[i][None, None]).sum(-1).argmin(-1); m.G[-1] = m.G[-1] + .10 + .39 * np.clip(1 - q_ / (.12 + .75 * wide[i].mean()), 0, 1) * smooth(0, 1, np.minimum(i - a, b - 1 - i) / 5.)[k_]; m.N[-1] = m.N[-1] * np.where(m.N[-1][..., 1:2] < 0, -1, 1)
            for _ in range(int(rng.poisson(len(i) * .19 * .8))):          # and what was heavy enough to stay: pebbles, a mussel here and there
                k = int(rng.integers(len(i))); q = rng.uniform(.35, .95); g = p[i][k] + o[i][k] * (w[k] * q + .03); y = float(lies(g[0], g[1], False)) + h[k] * float(np.interp(q, Q, rise))
                with m.at((g[0], y, g[1]), yaw=rng.uniform(0, 360)):
                    if rng.random() < .22: underfoot.shell(m, rng, rng.uniform(.04, .06))
                    else: b = rng.uniform(.012, .038) * rng.uniform(.6, 1.2); fields.boulder(m, (b, b * rng.uniform(.5, .8), b * rng.uniform(.65, 1)), rng, rng.uniform(0, 90), rgb('#857b6b') * rng.uniform(.75, 1.25), 6, 3, solid=False)


def tracks(m, rng):
    """Where the Herons walk every day (the network in game/heron.gd), and the mud lay deep enough to take a print: three long toes. It lies flat on the street, and only the way it takes the light says how deep it is.
    As h_foot and h_toe in things.py would leave it: a rubber sole with its tread under each toe, and the point of the claw beyond it. The bones never touch, and the hub only where it sank."""
    src = open('../game/heron.gd').read(); at = {k: tuple(map(float, v)) for k, *v in re.findall(r'(\w+) = \[(-?[\d.]+), (-?[\d.]+)\]', src)}; links = re.findall(r'"([A-Z]2?)([A-Z]2?)"', src[src.index('LINKS'):src.index('HIPS')]); n = 0
    net = Embree(m.P[0]); at_ = np.array([0, .78, .90, 1.0, 1.12, 1.4, 1.9]); deep_ = np.array([-.034, -.034, -.026, 0, .007, .003, 0.])          # across half a mark, in half-widths: flat floor, wall, a low lip, and out
    across = np.concatenate([-at_[:0:-1], at_]); K = len(across) - 1; WET = np.array([.072, .056, .038])          # down there the sun doesn't reach
    PAD = np.array([[.440, .452, .466, .482, .500, .518, .536, .554, .572, .590, .608, .624, .638, .650], [.034, .052, .060, .062, .060, .062, .060, .062, .060, .062, .060, .060, .052, .034], [0, .8, 1.05, .9, 1.05, .9, 1.05, .9, 1.05, .9, 1.05, 1.05, .8, 0]])          # how far out, half as wide, how deep: the sole
    CLAW = np.array([[.800, .830, .865, .900, .930, .950, .965], [.007, .013, .018, .021, .020, .014, .006], [0, .3, .7, 1.2, 1.3, .9, 0]])
    def up_(by=.006):
        P, N = m.P[-1], m.N[-1]; N = N * np.sign(N[..., 1:2]); y = net(P[..., 0], P[..., 2]); m.P[-1] = np.stack([P[..., 0], y + by, P[..., 2]], -1); m.N[-1] = N
        t = m.P[-1]; f_ = np.cross(t[:, 1] - t[:, 0], t[:, 2] - t[:, 0])[:, 1] < 0
        if f_.mean() > .5:
            for l in 'PNCSG': A = getattr(m, l)[-1]; setattr(m, l, getattr(m, l)[:-1] + [A[:, ::-1] if hasattr(A, 'ndim') and A.ndim > 1 else A])
    def toe(o, yaw, s, k_):
        c, z_ = math.cos(yaw), math.sin(yaw); w0 = rng.uniform(0, 60)
        for (U, W, D), lip in ((PAD, .070), (CLAW, .034)):
            def f(u, v, k=k_):
                r = u; a = across[np.round(v * K).astype(int)]; w = np.interp(u, U, W) * (1 + .20 * (noise(np.stack([u * 14 + w0, u * 0, a * .5], -1)) - .5)) * s
                q = np.sign(a) * (np.minimum(abs(a), 1) * w + np.maximum(abs(a) - 1, 0) * lip); x, z = o[0] + c * r - z_ * q, o[1] + z_ * r + c * q
                h = np.interp(abs(a), at_, deep_) * np.interp(u, U, D) * (.85 + .4 * noise(np.stack([x * 7, x * 0, z * 7], -1))); return np.stack([x, h * k, z], -1)
            for a, b, kind in ((0, 3, COBBLE), (3, 9, PLAIN), (9, K, COBBLE)):
                m.grid(lambda u, v: f(np.interp(1 - u, np.linspace(0, 1, len(U)), U), (a + (b - a) * v) / K), len(U) - 1, b - a, WET if kind == PLAIN else '#85785f', kind, sway=lambda u, v: u * 0 + 1., solid=False)
                if kind == PLAIN:          # the light comes down the middle, less under the walls, and the tread shows: one flat black and it's a shape cut out of paper
                    P = m.P[-1]; x, z = P[..., 0] - o[0], P[..., 2] - o[1]; r, q = c * x + z_ * z, abs(c * z - z_ * x); m.C[-1] = m.C[-1] * (np.interp(q / (np.interp(r, U, W) * s), [0, .45, .8, 1], [2.7, 2.2, 1.1, .7]) * (1 + 1.6 * (1.05 - np.clip(np.interp(r, U, D), .8, 1.05)) / .25 * (W.max() > .05)))[..., None]
                up_()
    def hub(o, k_):
        for a, b, kind, n_ in ((0, .118, PLAIN, 3), (.118, .19, COBBLE, 3)):
            def f(u, v, k=.55 * k_): r = a + (b - a) * v; t = 2 * math.pi * u; return np.stack([o[0] + r * np.cos(t), np.interp(r, [0, .05, .10, .118, .135, .16, .19], [-.030, -.030, -.030, 0, .007, .003, 0]) * k, o[1] + r * np.sin(t)], -1)
            m.grid(f, 14, n_, WET if kind == PLAIN else '#85785f', kind, sway=lambda u, v: u * 0 + 1., solid=False); up_(.0076)
    trod = np.zeros((0, 2))
    for a, b in links:
        p, q = np.array(at[a]), np.array(at[b]); L = np.linalg.norm(q - p); d = (q - p) / L; side = np.array([-d[1], d[0]])
        for i in range(int(L / 1.55)):
            for k, (out, on) in enumerate(((-1.25, 1.10), (1.25, 1.10), (0, -1.75))):
                o = p + d * ((i + k / 3) * 1.55 + on) + side * out + rng.normal(0, .07, 2); near = o + 1.0 * np.array([[1, 0], [-1, 0], [0, 1], [0, -1], [0, 0]]); h = height(near[:, 0], near[:, 1])
                if paved(near[:, 0], near[:, 1]).max() > .14 or np.ptp(h) > .10 or rng.random() < .45 or not (-45 < o[0] < 43 and -51 < o[1] < 49): continue
                g = math.atan2(d[1], d[0]) + rng.normal(0, .12); deep = rng.uniform(.35, 1.0)          # some fresh, some half filled
                own_ = np.concatenate([o + np.outer(np.linspace(0, 1.08, 9), (math.cos(g + j * 2.0944), math.sin(g + j * 2.0944))) for j in range(3)])
                if len(trod) and np.linalg.norm(trod[:, None] - own_, axis=2).min() < .26: continue          # one trodden across another would only be a tangle
                trod = np.concatenate([trod, own_]); n += 1
                if deep > .7: hub(o, deep * .7)
                for j in (0, 1, 2): toe(o, g + j * 2.0944, rng.uniform(.9, 1.05), deep)
    print('prints', n)


class Embree:
    """How high the ground is as it's drawn: asked straight down."""
    def __init__(s, P): s.s = rs.EmbreeScene(); TriangleMesh(s.s, P.astype('f4')); s.P = P
    def __call__(s, x, z):
        o = np.stack([x, x * 0 + 9., z], -1).reshape(-1, 3).astype('f4'); r = s.s.run(o, np.broadcast_to(np.array([0, -1, 0], 'f4'), o.shape).copy(), output=1); return (9. - r['tfar']).reshape(x.shape)


def rock(m, x, y, z, s, seed, color='#857b6b'):
    """A boulder off the hill, bedded in the silt, and what has come off it lying about its foot."""
    rng = np.random.default_rng(seed + 100); near = -96 < z < 90 and abs(x) < 75; sq = np.array([1.0, rng.uniform(.62, .98), rng.uniform(.72, 1.1)]); tone = rng.uniform(.82, 1.08)
    with m.at((x, y, z), yaw=rng.random() * 360, scale=s):
        fields.boulder(m, sq, rng, seed, rgb(color) * tone, *((34, 20) if near and s > .8 else (24, 14) if near else (16, 9)))
        if near:
            for _ in range(int(rng.integers(2, 6))):
                a, r, b = rng.uniform(0, 6.28), rng.uniform(1.0, 1.5), rng.uniform(.06, .17); q = (math.cos(a) * r, math.sin(a) * r * sq[2]); g = m.point((q[0], 0, q[1])); g = (float(lies(g[0], g[2])) - y) / s if y < 20 else .25
                with m.at((q[0], g + b * .12, q[1]), yaw=rng.uniform(0, 360), pitch=rng.normal(0, 14), scale=b * 1.15): fields.boulder(m, (1, rng.uniform(.5, .8), rng.uniform(.65, 1)), rng, rng.uniform(0, 90), rgb(color) * tone * rng.uniform(.8, 1.05), 9, 5, solid=False)


def streets(x, z):
    x, z = np.asarray(x, float), np.asarray(z, float)
    r = lambda a, b, c, d: (np.minimum(smooth(a - .3, a + .3, x), 1 - smooth(b - .3, b + .3, x)) * np.minimum(smooth(c - .3, c + .3, z), 1 - smooth(d - .3, d + .3, z)))
    return np.maximum.reduce([r(-46, -36, -52, 50), r(-36, 44, -46, -37), r(-36, 44, -23, 16), r(-36, 44, 18, 28), r(-36, 44, 36, 50), r(11, 17, -38, -22)])


def paved(x, z):
    x, z = np.asarray(x, float), np.asarray(z, float)
    hill_ = (x < RAMP[1]) * (x > RAMP[0]); crown = smooth(0, 1.2, np.minimum(x + 43.8, -38.0 - x)) * smooth(26, 14, z)          # on the hill it was washed off the middle, and lies along the wall and at the foot
    drift = smooth(.46, .62, fbm(np.stack([x * .13 + 7, x * 0 + 2.2, z * .13], -1)) - .22 * crown + .16 * hill_ * smooth(-38.0, -36.6, x) + .10 * hill_ * smooth(15, 21, z) + .10 * (np.abs(z - 15) < 2.5) + .08 * (np.abs(z + 11) < 2) - .16 * np.exp(-((x - 2) ** 2 + (z - 1) ** 2) / 90))
    return (1 - drift) * streets(x, z)


def level(x, z): t = terrace(z); return smooth(.30, .04, np.abs(banked(x, z, t) - t))          # nobody paved the banks


def underlaid(m, i=-1):
    """What the ground's last piece is, stone or silt, and how deep in silt the stones are."""
    x, z = m.P[i][..., 0], m.P[i][..., 2]; l = level(x, z); m.K[i] = np.where((streets(x, z) * l).max(1) > .02, COBBLE, GROUND).astype(float); m.S[i] = np.where((m.K[i] == COBBLE)[:, None], 1 - paved(x, z) * l, 0.)


def leaves(m, cx, hw, y, h, z, color, ang, rng):
    """A pair of doors meeting at cx, hung at z and opening inwards. The right one is the left one stood on its head."""
    pr.plank_door(m, cx - hw, y, hw - .006, h, color, ang, rng, z=z)
    with m.at((cx + hw, y + h + .015, 0), roll=180): pr.plank_door(m, 0, 0, hw - .006, h, color, ang, rng, z=z, up=-1)


def boarded(m, cx, hw, y, rise, z, color, rng, n=8, kind=WOOD, seg=3):
    """The round head of an arch, filled with upright boards."""
    e = lambda x: y + rise * math.sqrt(max(0., 1 - ((x - cx) / hw) ** 2)) + .01
    for i in range(n):
        q = np.linspace(cx - hw + 2 * hw * i / n + .003, cx - hw + 2 * hw * (i + 1) / n - .003, seg + 1); c = pr.tint(color, rng, .78, 1.08)
        for a, b in zip(q, q[1:]): m.quad((a, y, z), (b, y, z), (b, e(b), z), (a, e(a), z), c, kind, (0, 0, 1))
    m.quad((cx - hw, y, z - .03), (cx + hw, y, z - .03), (cx + hw, y + rise, z - .03), (cx - hw, y + rise, z - .03), DARK, WOOD, (0, 0, 1), solid=False)


def retaining(m, x0, x1, z, lo, hi, rng, gaps=(), parapet=True, arches=False, proud=.07, clear=()):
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
                r3 = np.random.default_rng(int(abs(a) * 10 + o[0] * 100)); hw_, sp = (o[2] - o[0]) / 2, o[3] - 1.1
                if abs(a + c + 4.67) < .1:                   # where the row did its washing
                    with m.at((c, 0, 0)): places.washplace(m, r3); mark(m, 'odds', 'balsam~wash~0', (.61, 1.4335, -.98), 30); mark(m, 'odds', 'flask~wash~1', (.70, 1.4335, -.96), 200)
                elif r3.random() < .7:                         # a store: two square leaves, and the round of the arch boarded in above them, or they'd never open
                    dc = rng.choice(['#5d8790', '#7f9a72', '#b5735a', '#b9a57a']); leaves(m, c, hw_, .02, sp - .10, -.36, dc, 0, r3)
                    m.box((2 * hw_, .17, .16), WOODD, WOOD, .014, pos=(c, sp + .01, -.36), solid=False); boarded(m, c, hw_, sp, 1.1, -.36, dc, r3)
                else: m.quad((o[0], 0, -.34), (o[2], 0, -.34), (o[2], o[3], -.34), (o[0], o[3], -.34), STN2, ASHLAR, (0, 0, 1))          # walled up, before anybody's time
                pr.arch(m, c, o[3] - 1.1, (o[2] - o[0]) / 2, 1.1, 11, .33, -.13, .17, STN, CHALK, rng, .028)
            ledge = [(q, H - .02, .06) for q in np.linspace(.3, L - .3, 9)] if parapet else []
            for t, f, stones in courses(np.random.default_rng(3)):          # here and there one of the wall's own stones stands out from it
                for y1 in np.arange(math.ceil((lo + t * 4) / 4) * 4 - t * 4, hi, 4) - lo:
                    y0 = y1 - (f - t) * 4
                    for c, d, _, _ in stones:
                        for u in np.arange(math.floor(a / 4) * 4 + c * 4 - 4, b, 4) - a:
                            v = u + (d - c) * 4
                            if u < .05 or v > L - .05 or y0 < .1 or y1 > H - .05 or rng.random() > proud * 1.3 or any(o[0] - .5 < v and u < o[2] + .5 and y0 < o[3] + .4 for o in holes) or any(p - e < v + a and u + a < q + e and y0 < t_ and y1 > s_ for p, q, s_, t_ in clear for e in (.1,)): continue
                            e = rng.uniform(.03, .075); m.box((v - u - .03, y1 - y0 - .03, .2), STN, ASHLAR, .022, pos=((u + v) / 2, (y0 + y1) / 2, e - .1), solid=False); q = rng.uniform(u + .1, v - .1); ledge += [] if any(p < q + a < q_ and s_ < y0 < t_ + 2.0 for p, q_, s_, t_ in clear) else [(q, y0 + .03, e * .5)]
            if parapet:
                m.box((L, .8, .45), STN2, ASHLAR, .02, pos=(L / 2, H + .4, -.3)); r4 = np.random.default_rng(int(L * 77)); k = max(1, round(L / 1.6))
                for i in range(k): m.box((L / k - .010, .15, .20), pr.tint(STN2, r4, .92, 1.05), STONE, .028, pos=((i + .5) * L / k, H + .012, -.028), solid=False)          # a string course, where the wall stops and the parapet starts
                k = max(1, round(L / 1.25))
                for i in range(k): m.box((L / k - .02, .16, .62), STN, STONE, .045, pos=((i + .5) * L / k, H + .87, -.3), solid=False)
            if parapet and not arches:                       # flat stones along the top, behind the parapet
                r2 = np.random.default_rng(int(L * 100)); x = 0.0; m.quad((0, H + .012, -.52), (L, H + .012, -.52), (L, H + .012, -1.12), (0, H + .012, -1.12), '#6d6455', STONE, (0, 1, 0), solid=False)
                while x < L - .01: w = min(r2.uniform(.8, 1.45), L - x); w = L - x if L - x - w < .4 else w; m.box((w - .014, .12, .61), np.asarray(rgb(STN2)) * r2.uniform(.84, 1.08), STONE, .018, pos=(x + w / 2, H - .022 + r2.normal(0, .004), -.822), solid=False); x += w
            if ledge: weeds(m, ledge, rng, int(L * 6), (.4, 1.6), .032, hang=True)          # weed hangs where water drips


SPOUTS = lambda a, b: [x for x in np.arange(-33.5, 60, 4.6) if a + .6 < x < b - .6]          # the shader draws the lime under them, so it knows these places too


def spout(m, x, y, z, rng):
    """A weephole in a wall that faces +z, its spout, and the weed that drinks from it."""
    with m.at((x, y, z), yaw=rng.normal(0, 2)):          # a gutter cut in one long stone, built into the wall
        c = np.asarray(rgb(STN)) * rng.uniform(.8, .98); arc = np.linspace(0, math.pi, 9); wx, L_ = .115, float(rng.uniform(.26, .34)); trough = [(.066 * math.cos(a), .012 - .062 * math.sin(a)) for a in arc]; ring = [(wx, .012), *trough, (-wx, .012), (-wx + .02, -.115), (wx - .02, -.115)]
        for (xa, ya), (xb, yb) in zip(ring, ring[1:] + ring[:1]): k = 0 if ya < -.1 and yb < -.1 else 1; n = norm(np.array([yb - ya, xa - xb, 0.])); m.quad((xa, ya, -.05), (xb, yb, -.05), (xb, yb + (0 if yb > -.05 else .03), L_), (xa, ya + (0 if ya > -.05 else .03), L_), c * (.55 if k and abs(xa) < .07 and abs(xb) < .07 else 1), STONE, tuple(n), solid=False)
        low = lambda a: (wx * math.cos(a), max(-.085, -.02 - .10 * math.sin(a))); m.tris(*(lambda q: (q, [[(0, 0, 1)] * 3] * len(q)))([[(xa, ya, L_), (xb, yb, L_), (ub, vb, L_)] for (xa, ya), (xb, yb), (ub, vb) in [((.115, .012), (.066, .012), (.095, -.085)), ((-.066, .012), (-.115, .012), (-.095, -.085)), ((.066, .012), (0, -.050), (.095, -.085)), ((0, -.050), (-.066, .012), (-.095, -.085)), ((.095, -.085), (0, -.050), (-.095, -.085))]]), c, STONE, solid=False)
        m.quad((-.066, .012, .003), (.066, .012, .003), (.066, .10, .003), (-.066, .10, .003), '#171a18', PLAIN, (0, 0, 1), solid=False); m.box((.40, .13, .10), STN2, STONE, .02, pos=(0, .165, -.012), solid=False)
    weeds(m, [(x + rng.normal(0, .035), y - .095, z + rng.uniform(.03, L_ - .02)) for _ in range(12)], rng, 26, (.22, .62), .026, hang=True)


def fittings(m, x0, x1, z, lo, hi, rng, gaps=()):
    """What two hundred years of keeping a wall up leaves on it: spouts, and the plates on the ends of the ties."""
    free = lambda x, r: all(x < a - r or x > b + r for a, b in gaps)
    for x in SPOUTS(x0, x1):
        if free(x, .8): spout(m, x, lo + .92, z, rng)
    for x in np.arange(x0 + 4.4, x1 - 1, 9.2):
        if not free(x, 1.2): continue
        with m.at((x, hi - 1.25, z + (-.016 if x > 30 and (z < 0 or x > 40) else -.063)), roll=rng.normal(0, 5)):          # an S of wrought iron flat against the stones, which stand prouder at that end, a square washer and the nut
            a = np.linspace(-.5, 1.0, 12) * math.pi; top = np.column_stack([-.135 * np.cos(a), .15 + .135 * np.sin(a)])[::-1]; s = np.vstack([top, -top[::-1]]); s = np.column_stack([s, np.full(len(s), .020)])
            m.tube([tuple(q) for q in s], [.020] + [.030] * (len(s) - 2) + [.020], '#4a3a30', METAL, 7, solid=False)
            m.box((.13, .13, .030), '#43352c', METAL, .006, pos=(0, 0, .045), solid=False, fine=True); m.box((.066, .066, .044), '#51402f', METAL, .010, pos=(0, 0, .078), solid=False, fine=True)


def high_water(m, x, y, z):
    """The stone on the quay where they cut how high the river came, back when a flood was the worst it could do."""
    with m.at((x, y, z)):
        m.box((.74, 1.72, .16), CHALK, STONE, .03, pos=(0, .86, 0), solid=False); f = .0815; ink = lambda V: np.ones(V.shape) * rgb('#4a4238')
        pr.lettered(m, 'HIGH WATER', 0, 1.50, .072, ink, f, .15)
        for h, year in ((.21, '1874'), (.52, '1902'), (.74, '1888'), (1.16, '1911')): pr.stroke(m, [(-.31, h), (.02, h)], .012, f, '#4a4238'); pr.lettered(m, year, .17, h - .034, .080, ink, f, .15)
        pr.lettered(m, 'NOW', -.17, 1.335, .055, ink, f, .15); pr.stroke(m, [(-.02, 1.30), (-.02, 1.44)], .011, f, '#4a4238'); pr.stroke(m, [(-.065, 1.39), (-.02, 1.445), (.025, 1.39)], .011, f, '#4a4238')          # somebody added this later, by hand


def back_wall(m, rng):
    """Behind the upper row, where the hill was cut away for the houses: buttressed, drained, capped level with the slope above."""
    x0, x1, z, H = -36.1, 60.0, -58.9, BACK - UPPER
    retaining(m, x0, x1, z, UPPER, BACK, rng, parapet=False, proud=0)
    x = x0
    while x < x1:                                            # capping stones, no two quite in line
        w = min(rng.uniform(1.0, 1.7), x1 - x); m.box((w - .018, .17, 1.34), np.asarray(rgb(STN)) * rng.uniform(.86, 1.08), STONE, .04, pos=(x + w / 2, BACK + .065 + rng.normal(0, .006), z - .55 + rng.normal(0, .012)), solid=False); x += w
    m.box((x1 - x0, .15, 1.30), STN, STONE, 0, pos=((x0 + x1) / 2, BACK + .065, z - .55)); pr.drop(m)
    for i, x in enumerate(np.arange(x0 + 5.5, EAST + 6, 9.2)):          # buttresses, stepped back as they go up
        for y0, y1, d in ((-.4, 1.25, .92), (1.25, 2.35, .62), (2.35, 2.95, .34)):
            m.box((.86, y1 - y0, d + .3), STN2, ASHLAR, .025, pos=(x, UPPER + (y0 + y1) / 2, z + d / 2 - .15))
            with m.at((x, UPPER + y1 + .055, z + d / 2 - .02), pitch=9): m.box((.98, .13, d + .16), np.asarray(rgb(STN)) * rng.uniform(.88, 1.05), STONE, .03, solid=False)
    for x in SPOUTS(x0, x1 - 8): spout(m, x, UPPER + .92, z, rng)
    pts = [(q, UPPER + .02, z + .10 + .10 * rng.random()) for q in np.arange(x0 + .6, x1 - 9, .22)]; weeds(m, pts, rng, 620, (.18, .75), .03, keep=lambda q: q[:, 2] > z + .02)


def steps(m, x, z_top, y_top, y_bot, w, rng, run=.34, rise=.175):
    """Stairs going down towards +z from (x, y_top, z_top). Returns where they end."""
    n = round((y_top - y_bot) / rise); rise = (y_top - y_bot) / n
    for i in range(n):
        y = y_top - (i + 1) * rise
        m.box((w + rng.uniform(-.03, .03), .22, run + .07), STN if i % 4 else CREAM, STONE, .03, pos=(x + rng.normal(0, .012), y - .11 + rng.normal(0, .006) + .014 * (i == n - 1), z_top + (i + .5) * run), solid=False)          # the last stands a finger proud of the street
        m.box((w, 1.0, run), STN2, STONE, .01, pos=(x, y - .7, z_top + (i + .5) * run), solid=False)
    z1 = z_top + n * run
    r2 = np.random.default_rng(int(abs(z_top) * 10)); cut = [-w / 2, -w / 2 + w * r2.uniform(.28, .38), w / 2 - w * r2.uniform(.28, .38), w / 2]          # the stones at the head of them, worn like the rest
    for a, b in zip(cut, cut[1:]): m.box((b - a - .012, .26, .60), np.asarray(rgb(STN)) * r2.uniform(.9, 1.06), STONE, .03, pos=(x + (a + b) / 2, y_top - .115 + r2.normal(0, .003), z_top - .24), solid=False)
    A, B, C, D = (x - w / 2, y_top, z_top - .1), (x + w / 2, y_top, z_top - .1), (x + w / 2, y_bot, z1), (x - w / 2, y_bot, z1)
    m.col.append(np.array([[m.point(q) for q in t] for t in ((A, D, C), (A, C, B))]))
    for sx in (-1, 1):                               # stepped side walls
        k = 5
        for i in range(k):
            a, b = i / k, (i + 1) / k
            yt = y_top + (y_bot - y_top) * a + .75
            m.box((.4, yt - y_bot + .5, (z1 - z_top) / k), STN2, ASHLAR, 0, pos=(x + sx * (w / 2 + .207), (yt + y_bot - .5) / 2, z_top + (a + b) / 2 * (z1 - z_top)))
            m.box((.54, .14, (z1 - z_top) / k + .1), STN, STONE, .04, pos=(x + sx * (w / 2 + .2), yt + .05, z_top + (a + b) / 2 * (z1 - z_top)), solid=False)
    return z1


def dial(m):
    """The church clock, a metre across the numerals: stone ring, enamel face, and hands dark enough to read from the quay. It stopped at the hour the valves closed."""
    INK = '#22262c'; o = dict(solid=False)
    m.lathe([(1.215, -.02), (1.215, .100), (1.195, .125), (1.150, .130), (1.120, .118), (1.075, .118), (1.050, .100), (1.045, .060)], CHALK, STONE, 72, **o)
    m.lathe([(1.050, .060), (1.0, .064), (.5, .068), (0, .070)], '#ddd6c2', METAL, 60, **o)
    for r in (1.000, .915): m.lathe([(r + .007, .060), (r + .007, .0725), (r - .007, .0725), (r - .007, .060)], INK, METAL, 72, **o)
    for i in range(60):
        a = i * math.pi / 30; w, l = (.034, .070) if i % 5 == 0 else (.012, .070)
        with m.at((.9575 * math.sin(a), 0, -.9575 * math.cos(a)), yaw=-math.degrees(a)): m.box((w, .016, l), INK, METAL, 0, pos=(0, .064, 0), **o)
    W_ = {'I': .058, 'V': .150, 'X': .150}; S_ = {'I': ((.5, .5, .034),), 'V': ((.12, .5, .036), (.88, .5, .017)), 'X': ((.12, .88, .036), (.88, .12, .017))}
    for i, n in enumerate(['XII', 'I', 'II', 'III', 'IIII', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI']):
        a = i * math.pi / 6
        with m.at((.765 * math.sin(a), .070, -.765 * math.cos(a)), yaw=-math.degrees(a)):
            k = .82 if len(n) > 3 else 1.0; x = -sum(W_[c] for c in n) * k / 2; wide = -2 * x
            for q in (-.118, .118): m.box((wide + .01, .012, .012), INK, METAL, 0, pos=(0, 0, q), **o)
            for c in n:
                w = W_[c] * k
                for x0, x1, t in S_[c]: p0, p1 = x + x0 * w, x + x1 * w; L = math.hypot(p1 - p0, .236); h_ = m.at(((p0 + p1) / 2, 0, 0), yaw=math.degrees(math.atan2(p1 - p0, .236))); h_.__enter__(); m.box((t * k, .012, L), INK, METAL, 0, **o); h_.__exit__(None, None, None)
                x += w
    for an, l, wd, up in ((215, .58, .150, .088), (62, .90, .105, .108)):          # spade hands
        with m.at((0, up, 0), yaw=an):
            m.box((.050, .012, .55 * l + .19), '#1d2836', METAL, .003, pos=(0, 0, (.19 - .55 * l) / 2), **o); m.box((.064, .014, .07), '#1d2836', METAL, .004, pos=(0, 0, .17), **o)
            z0, z1, z2 = -.54 * l, -.69 * l, -l; t = [[(0, .012, z0), (wd * .62, 0, z1), (0, .016, z1)], [(0, .012, z0), (0, .016, z1), (-wd * .62, 0, z1)], [(0, .016, z1), (wd * .62, 0, z1), (0, .002, z2)], [(0, .016, z1), (0, .002, z2), (-wd * .62, 0, z1)]]
            m.tris(t, [[(s_ * .2, .98, 0)] * 3 for s_ in (1, -1, 1, -1)], '#1d2836', METAL, solid=False)
    m.lathe([(.055, .06), (.055, .118), (.045, .130), (0, .134)], '#1d2836', METAL, 24, **o)


CHALKED = {0: ('#26221f', .16, '96 STEPS'), 1: ('#234a6b', .13, 'TOMAS GOT 97'), 2: ('#26221f', .10, 'TOMAS WAS LATE'), 6: ('#7d2f1d', .12, 'OSKAR SAT DOWN HERE'), 10: ('#26221f', .12, 'INES KNOWS A SHORT CUT'), 11: ('#7d2f1d', .13, "SHE WON'T TELL"), 12: ('#26221f', .13, 'NEARLY'), 13: ('#234a6b', .095, 'HOLD YOUR/EARS!')}          # there's a window in the way
COMING_DOWN = {15: ('#26221f', 'DID YOU', 'RING IT?'), 13: ('#234a6b', 'TOMAS SLID', 'FROM HERE'), 11: ('#234a6b', 'TO HERE'), 6: ('#7d2f1d', 'OSKAR?', 'COME ON'), 2: ('#234a6b', 'STILL 97')}          # on the wall ahead of you at the foot of a flight, where nobody climbing would look


def tower(m, x, z, rng):
    """The church tower: belfry just clear of the full lake."""
    W, base = 5.2, SQUARE
    lv = [(0, 4.2), (4.2, 8.4), (8.4, 12.6)]; j0 = len(m.P)
    with m.at((x, base, z)):
        for side in range(4):
            with m.at((0, 0, 0), yaw=side * 90):
                with m.at((-W / 2, 0, W / 2)):
                    ho = [(W / 2 - .85, 0, W / 2 + .85, 3.0, .85)] if side == 0 else []
                    ho += [(W / 2 - .3, y + 1.6, W / 2 + .3, y + 3.1, .3) for y in ((3.5,) if side == 0 else (4.2,) if side == 3 else (9.4, 13.8) if side == 1 else (4.2, 8.4, 12.4))]          # none where the church stands against it, nor where the stair goes by
                    m.wall(W, 17.2, ho, .55, CREAM, CHALK, PLASTER, PLASTER)
                    bel = [(.95, .5, 2.3, 3.4, .66), (2.9, .5, 4.25, 3.4, .66)]
                    with m.at((0, 17.6, 0)): m.wall(W, 4.2, bel, .5, CREAM, CHALK, PLASTER, PLASTER)
                    for (y, h, o) in ((17.2, .4, .28), (21.8, .45, .36), (4.3, .18, .1), (9.0, .18, .1)):
                        d_ = .58 if h > .3 else .42; m.box((W + 2 * o, h, d_ + o), STN, STONE, .06, pos=(W / 2, y + h / 2, (o - d_) / 2), solid=False)          # the thin ones stay inside the wall
                    m.box((W + .2, 1.0, .3), STN2, STONE, .06, pos=(W / 2, .5, .02), solid=False) if side else [m.box((W / 2 - .9, 1.0, .3), STN2, STONE, .06, pos=(q, .5, .02), solid=False) for q in ((W / 2 - .9) / 2, W - (W / 2 - .9) / 2)]
                    if side == 0:                             # cut stone round the door; the stair crosses behind its round head, so the head is filled, and the leaves stand under it, folded back on the wall
                        r3 = np.random.default_rng(96); c_ = W / 2; pr.arch(m, c_, 2.15, .85, .85, 9, .27, -.10, .15, STN, CHALK, r3)
                        for s in (-1, 1):
                            for i in range(5): m.box((.27 if i % 2 else .38, .425, .30), pr.tint(STN, r3, .9, 1.06), STONE, .02, pos=(c_ + s * (.838 + (.135 if i % 2 else .19)), .43 * i + .215, 0), solid=False)
                        m.box((2.1, .16, .74), STN2, STONE, .02, pos=(c_, -.02, -.20)); m.box((1.74, .20, .56), STN, STONE, .02, pos=(c_, 2.10, -.27)); boarded(m, c_, .85, 2.19, .81, -.12, STN2, r3, 1, STONE, 14); m.quad((c_ + .84, 2.19, -.22), (c_ - .84, 2.19, -.22), (c_ - .84, 2.98, -.22), (c_ + .84, 2.98, -.22), STN2, STONE, (0, 0, -1), solid=False); leaves(m, c_, .85, .07, 1.90, -.60, '#4f6f78', 176, r3)
                    for bx in (.95, 2.9):
                        pr.arch(m, bx + .675, 17.6 + 2.74, .675, .66, 9, .25, -.07, .13, STN, CHALK, rng)
                    m.box((.3, 3.1, .3), STN, STONE, .05, pos=(2.6, 17.6 + 1.9, .02), solid=False)
                    m.box((1.5, .16, .4), STN, STONE, .04, pos=(1.62, 18.05, .05), solid=False); m.box((1.5, .16, .4), STN, STONE, .04, pos=(3.57, 18.05, .05), solid=False)
                    if side in (0, 3):                         # clock faces, stopped at the hour the valves closed
                        with m.at((W / 2, 12.9, .020), pitch=90, scale=1.25), m.tag('dial'): dial(m)
        m.refine(j0, lambda k: .45 if k == PLASTER else None)          # so the light is asked for as often on the broad pieces as on the slivers round an arch
        quoins(m, W, W, 17.1)
        # spire: eight sides, tiled in bands
        s0, sh = W / 2 + .3, 9.0
        cs = [(math.cos(math.radians(22.5 + 45 * i)), math.sin(math.radians(22.5 + 45 * i))) for i in range(9)]
        for i in range(8):
            a, b = cs[i], cs[i + 1]; r0, r1 = s0 * 1.05, .28
            m.tiles((b[0] * r0, 22.2, b[1] * r0), (a[0] * r0, 22.2, a[1] * r0), (a[0] * r1, 22.2 + sh, a[1] * r1), (b[0] * r1, 22.2 + sh, b[1] * r1), SLATE if i % 2 else '#66747d', rng, .42, .5)
            m.quad((b[0] * r0, 22.2, b[1] * r0), (a[0] * r0, 22.2, a[1] * r0), (a[0] * r1, 22.2 + sh, a[1] * r1), (b[0] * r1, 22.2 + sh, b[1] * r1), '#3d4348', WOOD); m.under(SLATE if i % 2 else '#66747d')
        m.quad((-s0, 22.25, s0), (s0, 22.25, s0), (s0, 22.25, -s0), (-s0, 22.25, -s0), WOODD, WOOD, (0, -1, 0))
        with m.at((0, 22.2 + sh, 0)):
            m.lathe([(.3, -.3), (.3, 0), (.12, .15), (.06, .4), (.05, .7), (.24, .9), (.24, 1.1), (.05, 1.3), (.03, 2.4), (0, 2.45)], MUST, METAL, 10, solid=False)
            with m.at((0, 2.05, 0), yaw=28):
                m.box((.9, .05, .05), MUST, METAL, .01, solid=False); m.tris([[(.4, .22, 0), (.4, -.22, 0), (.75, 0, 0)], [(.4, -.22, .01), (.4, .22, .01), (.75, 0, .01)]], [[(0, 0, 1)] * 3, [(0, 0, -1)] * 3], MUST, METAL, solid=False)
                m.grid(lambda u, v: np.stack([-.45 - u * .45, (v - .5) * (.1 + .55 * u), np.sin(u * 5) * .04], -1), 5, 3, MUST, METAL, True, solid=False)
        # the foot of the stair: big worn flags in courses, no two the same length, hollowed a little where everyone turns
        rf = np.random.default_rng(961); half = W / 2 - .54; m.quad((-half, .020, half), (half, .020, half), (half, .020, -half), (-half, .020, -half), '#2c2620', PLAIN, (0, 1, 0)); z_ = -half
        while z_ < half - .01:
            dz = min(rf.uniform(.50, .74), half - z_); dz = half - z_ if half - z_ - dz < .35 else dz; x_ = -half
            while x_ < half - .01:
                dx = min(rf.uniform(.55, 1.05), half - x_); dx = half - x_ if half - x_ - dx < .40 else dx; q = np.array([x_ + dx / 2, z_ + dz / 2]); low_ = .012 * math.exp(-(np.linalg.norm(q - (-1.2, 1.2)) / .9) ** 2)
                with m.at((q[0], .012 - low_ + rf.normal(0, .0025), q[1]), yaw=rf.normal(0, .25), pitch=rf.normal(0, .25), roll=rf.normal(0, .25)): m.box((dx - .014, .06, dz - .014), pr.tint(['#b8a98c', '#a89a82', '#c2b190', '#9c9284'][int(rf.integers(4))], rf, .84, 1.08), STONE, .011, solid=False, fine=True)
                x_ += dx
            z_ += dz
        m.quad((-half, .04, half), (half, .04, half), (half, .04, -half), (-half, .04, -half), STN, STONE, (0, 1, 0)); pr.drop(m)
        with m.at((-W / 2 + .55, 0, .55), yaw=90): church.ringers(m)
        # belfry floor with a stair well, and the bell frame
        fy = 17.65
        for (a, b, c, d) in ((-1.05, 2.1, -2.1, 1.05), (1.05, 2.1, 1.05, 2.1), (-2.1, -1.05, -2.1, -1.3)):
            m.box((b - a, .2, d - c), WOODC, WOOD, pos=((a + b) / 2, fy - .1, (c + d) / 2)); pr.drop(m); k = max(1, round((d - c) / .19)); m.box((b - a, .12, d - c - .02), WOODD, WOOD, .02, pos=((a + b) / 2, fy - .13, (c + d) / 2), solid=False)
            for i in range(k): pr.plank(m, (b - a, .055, (d - c) / k - .006), WOODL if i % 3 else WOODC, ((a + b) / 2, fy - .0275, c + (i + .5) * (d - c) / k), rng, .008, .06, solid=False)
        for (a, b, c, d) in ((-1.05, -1.05, -1.25, 1.05), (-1.05, 1.05, 1.05, 1.05)):
            m.box((max(b - a, .07), .07, max(d - c, .07)), WOODD, WOOD, .012, pos=((a + b) / 2, fy + .92, (c + d) / 2)); m.box((max(b - a, .05), .05, max(d - c, .05)), WOODD, WOOD, .01, pos=((a + b) / 2, fy + .5, (c + d) / 2))
            for q in (0, 1): m.box((.09, 1.0, .09), WOODD, WOOD, .012, pos=(a + (b - a) * q, fy + .50, c + (d - c) * q))
            for i in range(1, 11):
                with m.at((a + (b - a) * i / 11, fy, c + (d - c) * i / 11)): m.box((.034, .92, .034), WOODC, WOOD, .006, pos=(0, .46, 0), solid=False, fine=True)
        for s in (-1, 1):                                          # the frame the bell hangs in
            m.box((.26, .30, 4.5), WOODD, WOOD, .025, pos=(s * 1.10, 21.24, 0), solid=False, fine=True); m.box((.30, .16, .34), WOODC, WOOD, .02, pos=(s * 1.10, 21.42, 0), solid=False, fine=True); m.box((.23, .10, .20), pr.IRONB, METAL, .012, pos=(s * 1.06, 21.50, 0), solid=False, fine=True)
        for t in (-1, 1): m.box((2.0, .20, .20), WOODD, WOOD, .02, pos=(0, 21.24, t * 1.55), solid=False, fine=True)
        mark(m, 'rooms', 'bell', (0, 21.45, 0))          # its rope is a thing of its own: game/life.gd
        # a stone stair winds up the inside: 4 flights a storey
        n = 96
        for i in range(n):
            k, j = divmod(i, 6)
            with m.at((0, (i + 1) * fy / n, 0), yaw=-(k % 4) * 90):
                m.box((.395, .070, 1.10), pr.tint(STN, rng, .88, 1.08), STONE, .016, pos=(-1.05 + (j + .5) * .35 - .012, -.035, -1.585), solid=False, fine=True)           # a tread with a lip, and the riser under it set back
                m.box((.36, .25, 1.06), pr.tint(STN2, rng, .86, 1.0), STONE, .006, pos=(-1.05 + (j + .5) * .35 + .012, -.185, -1.592), solid=False)
                if j == 5:
                    m.box((1.08, .27, 1.08), STN2, STONE, .012, pos=(1.59, -.197, -1.59), solid=False)          # landing: both its walls carry it
                    for a_, b_, c_, d_ in ((-.02, .466, -.08, 1.02), (.464, 1.08, -.08, .506), (.464, 1.08, .504, 1.02)): m.box((b_ - a_, .070, d_ - c_), pr.tint(STN, rng, .88, 1.08), STONE, .014, pos=(1.05 + (a_ + b_) / 2, -.030, -2.05 + (c_ + d_) / 2), solid=False, fine=True)
                if j == 5:                                    # pointed with mortar
                    for a_, b_, c_, d_ in ((.449, .481, -.08, 1.0), (.47, 1.06, .489, .521)): m.box((b_ - a_, .012, d_ - c_), '#6a6152', STONE, 0, pos=(1.05 + (a_ + b_) / 2, -.0115, -2.05 + (c_ + d_) / 2), solid=False)
                if j == 0 and k in CHALKED:                   # written on the way up, by people who write to you now
                    c_, h_, words = CHALKED[k]
                    with m.at((-1.0, 1.36 if k != 10 else .98, -2.0478), roll=math.degrees(math.atan2(fy / n, .35))):
                        for q, w_ in enumerate(words.split('/')):
                            with m.at((.06 * q, -.17 * q, 0)): church.chalk(m, w_, h_, rng, c_, 2.05)
                if j == 0 and k in COMING_DOWN:
                    r_ = np.random.default_rng(700 + k); c_, *lines = COMING_DOWN[k]
                    for q, words in enumerate(lines):
                        with m.at((-2.0478, 1.30 - .19 * q, -1.13), yaw=90, roll=r_.uniform(-3, 4)): church.chalk(m, words, .115, r_, c_, .86)
                if j == 5 and k % 4 == 3:
                    with m.at((1.55, 1.52, -2.05) if k < 15 else (1.85, 1.45, -2.10), scale=1.0 if k < 15 else .9): church.step_stone(m, i + 1, rng)
                if j == 2 and k < 15:                         # a rope to hold, through rings in the wall
                    r_ = fy / n / .35; pts = [(-1.15 + 2.2 * t, .92 + (-1.15 + 2.2 * t - (-1.05 + 2.5 * .35)) * r_ - .075 * abs(math.sin(t * 3 * math.pi)), -1.975) for t in np.linspace(0, 1, 25)]; m.tube(pts, .013, '#a08a62', CLOTH, 6, solid=False)
                    for t in range(4): p = pts[t * 8]; m.tube(pr.loop(.026, 13, 'yz', (p[0], p[1] + .006, p[2])), .0055, pr.IRONB, METAL, 5, solid=False); m.box((.05, .07, .012), pr.IRONB, METAL, .003, pos=(p[0], p[1] + .03, -2.046), solid=False); m.tube([(p[0], p[1] + .034, -2.045), (p[0], p[1] + .034, -1.985)], .007, pr.IRONB, METAL, 6, solid=False)
        church.clock_weights(m, fy - .2, rng); church.clock_works(m, fy); church.clock_rods(m, fy, W / 2 - .55)
        # collision as ramps with corner landings
        def ring(t):
            side = int(t + 1e-6) % 4; q = t - int(t + 1e-6)
            R = rot(side * 90); return R, q
        for k in range(16):
            R = rot(-(k % 4) * 90); ya, yb = fy * k / 16, fy * (k + 1) / 16
            pts = [(-2.05, ya, -2.05), (-2.05, ya, -1.05), (-1.05, ya, -1.05), (-1.05, ya, -2.05), (1.05, yb, -2.05), (1.05, yb, -1.05), (2.05, yb, -1.05), (2.05, yb, -2.05)]
            pts = [m.point(R @ np.array(p)) for p in pts]
            m.col.append(np.array([[pts[a] for a in t] for t in ((0, 1, 2), (0, 2, 3), (3, 2, 5), (3, 5, 4), (4, 5, 6), (4, 6, 7))]))
        mark(m, 'finds', 'belfry', (.7, fy + .002, -.9))
        weeds(m, [(q, 17.2, W / 2 + .3) for q in np.linspace(-2.5, 2.5, 12)] + [(W / 2 + .3, 17.2, q) for q in np.linspace(-2.5, 2.5, 12)], rng, 200, (.5, 2.4), .032, hang=True)


def nave(m, x, z, rng):
    L, D, H, base = 15.5, 9.0, 6.6, SQUARE
    with m.at((x, base, z)):
        c0 = len(m.P)
        for sz, yw in ((1, 0), (-1, 180)):
            with m.at((0, 0, 0), yaw=yw):
                with m.at((-L / 2, 0, D / 2)):
                    wi = [(L * (i + .5) / 4 - .6, 1.7, L * (i + .5) / 4 + .6, 5.2, .6) for i in range(4)]
                    m.wall(L, H, wi, .5, CREAM, CHALK, inset=.5)
                    for i, o in enumerate(wi):
                        c = (o[0] + o[2]) / 2
                        pr.arch(m, c, 4.6, .6, .6, 9, .23, -.07, .13, STN, CHALK, rng)
                        for s in (-1, 1): m.box((.215, 2.9, .2), STN, STONE, .03, pos=(c + s * .6925, 3.15, .02), solid=False)
                        m.box((1.8, .172, .4), STN, STONE, .04, pos=(c, 1.626, .06), solid=False)
                        with m.at((0, 0, -.27)): church.glazing(m, c, 1.7, 1.2, 4.6, .6, rng, what=(i + (sz < 0) * 2) % 4)
                    for i in range(5):
                        with m.at((L * i / 4, 0, 0)):             # a buttress in two stages, each with a sloped stone to throw the rain off
                            for y0, y1, d, wd in ((0, .62, 1.02, .82), (.62, 2.7, .86, .66), (2.7, 4.55, .52, .60)): m.box((wd, y1 - y0, d + .1), STN2, ASHLAR, .025, pos=(0, (y0 + y1) / 2, d / 2 - .05))
                            for y, d0, d1, wd in ((2.7, .86, .52, .74), (4.55, .52, 0, .68)):
                                a = math.atan2(.42 if d1 else .55, d0 - d1); l_ = (d0 - d1) / math.cos(a) + .10
                                with m.at((0, y + (d0 - d1) / 2 * math.tan(a) - .03, (d0 + d1) / 2 + .02), pitch=math.degrees(a)): m.box((wd, .11, l_), STN, STONE, .025, solid=False)
                                P = np.array([(s * wd * .45, yy, zz) for s in (-1, 1) for yy, zz in ((y, d1 - .05), (y, d0 - .02), (y + (d0 - d1) * math.tan(a) - .04, d1 - .05))]); m.tris([P[[0, 1, 2]], P[[3, 5, 4]]], [[(-1, 0, 0)] * 3, [(1, 0, 0)] * 3], STN2, ASHLAR, solid=False)
                            m.box((.90, .09, 1.10), STN, STONE, .03, pos=(0, .645, .49), solid=False)
                    for a, b in zip([0, *[L * i / 4 + .33 for i in range(1, 4)]], [*[L * i / 4 - .33 for i in range(1, 4)], L]):
                        a, b = a - .02 * (a == 0), b + .02 * (b == L)          # and round the corner, or its end lies in the face of the next wall          # between them a plinth, and a moulding under the eaves
                        m.box((b - a, .62, .16), STN2, ASHLAR, .02, pos=((a + b) / 2, .31, .02), solid=False); m.box((b - a, .09, .24), STN, STONE, .03, pos=((a + b) / 2, .645, .03), solid=False)
                    m.box((L + .04, .13, .30), STN, STONE, .03, pos=(L / 2, 6.02, .05), solid=False); m.box((L + .03, .10, .18), STN, STONE, .025, pos=(L / 2, 5.91, .03), solid=False)
        with m.at((0, 0, 0), yaw=90):
            with m.at((-D / 2, 0, L / 2)):
                m.wall(D, H, [(D / 2 - 1, 0, D / 2 + 1, 3.4, 1.0), (D / 2 - .6, 4.7, D / 2 + .6, 5.9, .6)], .5, CREAM, CHALK, inset=.5)
                for sd, an in ((1, 101), (-1, -84)):
                    with m.at((D / 2 - sd * .99, 0, -.46), yaw=an): church.door_leaf(m, .97, 2.4, .97, rng, '#3f6470', sd)
                pr.arch(m, D / 2, 2.4, 1., 1., 11, .32, -.09, .17, STN, CHALK, rng)
                for s in (-1, 1): m.box((.31, 2.4, .26), STN, STONE, .03, pos=(D / 2 + s * 1.145, 1.2, .04), solid=False)
                with m.at((D / 2, 5.3, -.012), pitch=90): m.lathe([(0, 0), (.62, 0), (.62, .08), (.85, .1), (.88, 0)][1:], STN, STONE, 32, solid=False)
                with m.at((D / 2, 5.3, -.488), pitch=-90): m.lathe([(.60, 0), (.60, .06), (.85, .08), (.88, 0)], STN, STONE, 32, solid=False)          # the same inside
                with m.at((D / 2, 5.3, 0), pitch=90): m.lathe([(.608, .02), (.608, -.52)], CHALK, PLASTER, 32, solid=False, flip=False)
                with m.at((D / 2, 5.3, -.25)): church.rose(m, .60, np.random.default_rng(53))
        rise = D / 2 * math.tan(math.radians(34))
        m.tris([[(L / 2, H, -D / 2), (L / 2, H, D / 2), (L / 2, H + rise, 0)]], [[(1, 0, 0)] * 3], CREAM, PLASTER); m.tris([[(L / 2 - .5, H, D / 2), (L / 2 - .5, H, -D / 2), (L / 2 - .5, H + rise, 0)]], [[(-1, 0, 0)] * 3], CHALK, PLASTER)
        # the south slope has fallen in: light falls on the pews
        for sz, hs in ((1, [(.42, .5, .2), (.6, .62, .17), (.52, .3, .1)]), (-1, [])):
            a, b, c, e = (-L / 2, H - .4, sz * (D / 2 + .6)), (L / 2 + .4, H - .4, sz * (D / 2 + .6)), (L / 2 + .4, H + rise + .05, 0), (-L / 2, H + rise + .05, 0)
            if sz < 0: a, b, c, e = b, a, e, c
            m.tiles(a, b, c, e, TERRA2, rng, .34, .46, holes=hs)
            if not hs: m.quad(a, b, c, e, np.asarray(rgb(TERRA2)) * .7, WOOD); m.under(TERRA2); m.quad(*(np.asarray(q, float) - (0, .07, 0) for q in (b, a, e, c)), WOODC, WOOD)          # below the lowest corner of any tile
            else:                                                  # boards under the tiles, but for where it all came down
                A, B, D_, E_ = (np.asarray(q, float) for q in (a, b, c, e)); at = lambda u, v: (0, -.07, 0) + (A + (B - A) * u) * (1 - v) + (E_ + (D_ - E_) * u) * v; n = 40
                for k in range(n):
                    u0, u1 = k / n, (k + 1) / n; mid = (u0 + u1) / 2; gaps = sorted((max(h[1] - math.sqrt(max(h[2] ** 2 - ((mid - h[0]) * L / 6.3) ** 2, 0)) * 1.05, 0), min(h[1] + math.sqrt(max(h[2] ** 2 - ((mid - h[0]) * L / 6.3) ** 2, 0)) * 1.05, 1)) for h in hs if abs(mid - h[0]) * L / 6.3 < h[2]); v = 0
                    for g0, g1 in gaps + [(1, 1)]:
                        if g0 > v + .02: v1 = min(g0 + (rng.uniform(-.03, .04) if g0 < 1 else 0), 1); m.quad(at(u1, v), at(u0, v), at(u0, v1), at(u1, v1), pr.tint(WOODC, rng, .8, 1.1), WOOD, solid=False)
                        v = max(v, g1)
            sl = math.degrees(math.atan2(rise + .45, D / 2 + .6))          # a board closes the edge under the tiles
            with m.at((L / 2 + .345, H + (rise - .35) / 2 - .035, sz * (D / 2 + .6) / 2), pitch=sl * sz): m.box((.05, .20, np.hypot(rise + .45, D / 2 + .6) - .02), WOODD, WOOD, .012, solid=False)
        for i in range(5):                                         # trusses stand over the buttresses, clear of the windows
            with m.at((np.clip(-L / 2 + L * i / 4, -L / 2 + .62, L / 2 - .72), 0, 0)): church.truss(m, D, H, rise, rng)
        for sz in (-1, 1):
            sl = lambda t, x, o=0: (x, H - .22 + (rise + .08) * t - o * .83, sz * (D / 2 * (1 - t) - o * .56))
            for t in (.34, .68): pr.beam(m, sl(t, -L / 2 + .5, .02), sl(t, L / 2 - .5, .02), .13, .15, WOODD, rng)
            for x in np.arange(-L / 2 + .9, L / 2 - .7, .52):
                br = sz > 0 and any(abs((x + L / 2) / L - u) < w for u, w in ((.42, .09), (.6, .10), (.52, .06)))         # snapped where the tiles came through
                for t0, t1 in (((0, rng.uniform(.10, .22)), (rng.uniform(.80, .9), 1)) if br else ((0, 1),)): pr.beam(m, sl(t0, x), sl(t1, x), .07, .09, WOODC, rng)
        church.inside(m, L, D, H, rise, [L * (i + .5) / 4 for i in range(4)], rng, hull)
        for i in range(5):
            for s in (-1, 1):
                if (i, s) == (2, 1): continue
                with m.at((L / 2 - 4.6 - i * 1.5, .042, s * 2.35), yaw=-90 + rng.normal(0, 3)): furniture(m, 'pew', rng)
        with m.at((0, .04, 1.9), yaw=62): church.fallen(m, m.fall, 1.6)          # and the tiles on and round them
        with m.at((-L / 2 + 1.6, 0, 0)):
            m.box((2.4, .2, 5), STN, STONE, .04, pos=(0, .1, 0)); church.altar(m, rng)
            for z_ in (-.85, .85):
                with m.at((-.45, 1.312, z_)): pr.candlestick(m, rng)
        stand(m, 'font', L / 2 - 2.6, .04, -2.9, 0, rng)
        for x_ in (-L / 4, L / 4):                           # from the tie beams
            with m.at((x_, H - .032, 0)), m.tag('chandelier'): pr.chandelier(m, rng)
        stand(m, 'lectern', -L / 2 + 2.35, .2, 1.95, -68, rng)          # on the step, turned to the pews: read from the altar side
        with m.at((-L / 2, 0, 0), yaw=-90), m.at((-D / 2, 0, 0)): m.wall(D, H, [], .4, CREAM, CHALK, inset=.4); m.tris([[(0, H, 0), (D, H, 0), (D / 2, H + D / 2 * math.tan(math.radians(34)), 0)]], [[(0, 0, 1)] * 3], CREAM, PLASTER); m.tris([[(D, H, -.4), (0, H, -.4), (D / 2, H + D / 2 * math.tan(math.radians(34)), -.4)]], [[(0, 0, -1)] * 3], CHALK, PLASTER)
        mark(m, 'finds', 'church', (-L / 2 + 1.4, 1.312, .4)); mark(m, 'rooms', 'church', (0, 0, 0))


def civic():
    m = Mesh(); rng = np.random.default_rng(11)
    tower(m, -9.6, -17.2, rng)
    nave(m, 1.2, -17.6, rng)
    m.box((.47, 7.9, 5.0), CREAM, PLASTER, .02, pos=(-6.775, SQUARE + 3.95, -17.2))          # built up between the two, and roofed like the church: nobody could have got in there to plaster it
    for s in (-1, 1):
        with m.at((-6.775, SQUARE + 8.80, -17.6 + s * 1.38), pitch=34 * s): m.box((.47, .14, 3.36), STN, STONE, .02, solid=False)
        x = -6.775 + s * .230; q = np.array([(x, SQUARE + 7.86, -17.6 - s * 2.72), (x, SQUARE + 7.86, -17.6 + s * 2.72), (x, SQUARE + 9.68, -17.6)]); m.tris([q if np.cross(q[1] - q[0], q[2] - q[0])[0] * s < 0 else q[[0, 2, 1]]], [[(s, 0, 0)] * 3], CREAM, PLASTER)          # and walled up to it
    return m


def walls():
    m = Mesh(); rng = np.random.default_rng(5)
    retaining(m, -36, 45, -22.9, SQUARE, UPPER, rng, gaps=[(12.0, 16.4)], arches=False)
    retaining(m, -36, 45, 17.1, LOWER, SQUARE, rng, gaps=[(12.2, 16.2)], arches=True)
    for a, b, z1 in ((-36, 12.0, 17.2), (12.0, 16.4, 15.9), (16.4, 45, 17.2)): m.quad(*((x, SQUARE + .010, z) for x, z in ((a, z1), (b, z1), (b, 14.985), (a, 14.985))), '#6d6455', STONE, (0, 1, 0), solid=False)          # what they're bedded in
    for i in range(65):                                      # flagstones over the arches; the stair goes down through the outer row
        for j, (z0, z1) in enumerate(((15.02, 16.115), (16.13, 17.26))):
            c, y = np.asarray(rgb(STN2)) * rng.uniform(.84, 1.08), SQUARE - .055 + rng.normal(0, .004); a = -36 + i * 81 / 65 + .0055; b = a + 1.235
            for a, b in ([(a, b)] if j == 0 else [(a, min(b, 12.0)), (max(a, 16.4), b)] if a < 16.4 and b > 12.0 else [(a, b)]):
                if b - a > .05: m.box((b - a, .16, (15.94 if j == 0 and a < 16.4 and b > 12.0 else z1) - z0), c, STONE, .02, pos=((a + b) / 2, y, (z0 + (15.94 if j == 0 and a < 16.4 and b > 12.0 else z1)) / 2))
    retaining(m, -36, 45, 36.1, QUAY, LOWER, rng, gaps=[(12.2, 16.2)], clear=[(x - 1.5, x + 1.5, 1.15, 2.3) for x in (-26.6, -17.4, -8.2, 1.0)])          # flat where the boats' names are
    fittings(m, -36, 45, 36.17, QUAY, LOWER, np.random.default_rng(61), [(12.2, 16.2)]); fittings(m, -36, 45, -22.83, SQUARE, UPPER, np.random.default_rng(62), [(12.0, 16.4)]); high_water(m, 11.35, QUAY + .02, 36.14)
    # side walls of the Long Hill, wherever it stands off the terrace beside it
    back_wall(m, np.random.default_rng(77))
    zs = np.arange(-59, 50, 2.0)
    for z in zs:
        r, t = float(height(-37, z + 1)), max(float(terrace(z + q)) for q in (.1, .5, 1)); lo, hi = min(r, float(terrace(z + 1))), max(r, t)          # as high as its higher end, or the terrace walls stand open there
        if hi - lo < .5: continue
        m.box((1.1, hi - lo + 1.3 + .8, 2.0), STN, ASHLAR, 0, pos=(-35.55, (lo + hi + .8 - 1.3) / 2, z + 1)); m.box((1.25, .16, 2.02), STN, STONE, .05, pos=(-35.55, hi + .88, z + 1), solid=False)
    z = steps(m, 14.2, -23.6, UPPER, SQUARE, 4.0, rng); z = steps(m, 14.2, 16.2, SQUARE, LOWER, 3.8, rng); steps(m, 14.2, 35.2, LOWER, QUAY, 3.8, rng)
    with m.at((14.2, UPPER, -23.75)): church.gate(m, 4.0, 1.15, rng)
    # the bridge over the old river
    with m.at((-41, QUAY, 57), yaw=90):
        L = 22
        m.wall(L, 3.6, [(2.5, 0, 9.8, 2.9, 2.7), (12.2, 0, 19.5, 2.9, 2.7)], 5.4, STN2, STN2, STONE, STONE) if False else None
        for s in (-1, 1):
            with m.at((-L / 2, -3.6, s * 2.6)):
                with m.at((0, 0, 0) if s > 0 else (L, 0, 0), yaw=0 if s > 0 else 180): m.wall(L, 4.4, [(1.5, 0, 9.6, 3.3, 3.1), (12.4, 0, 20.5, 3.3, 3.1)], .6, STN, STN2, ASHLAR, STONE)
        for c in (-5.45, 5.45): m.grid(lambda u, v: np.stack([c + 4.06 * np.cos(math.pi * u), -3.4 + 3.11 * np.sin(math.pi * u), (v - .5) * 4.2], -1), 28, 6, STN2, ASHLAR, two_sided=True, solid=False, sway=lambda u, v: 10 + 3.62 * math.pi * u)          # the vaults, whose courses follow the curve
        m.box((L - .04, .40, 5.16), STN2, STONE, .05, pos=(0, -.08, 0)); m.box((1.6, 3.4, 5.14), STN2, STONE, .05, pos=(0, -2, 0))          # inside the walls, not in their faces
        m.box((.9, 5.0, 5.9), STN2, ASHLAR, .04, pos=(-L / 2 + .3, -2.41, 0))          # what the far end stands on
        m.grid(lambda u, v: np.stack([(u - .5) * (L - .04), .124 + .055 * (1 - np.abs(2 * v - 1) ** 2.2), (.5 - v) * 4.06], -1), 24, 14, STN2, COBBLE, sway=lambda u, v: .10 + .75 * np.abs(2 * v - 1) ** 3 + .22 * np.sin(u * 19 + 3 * v) ** 2 + .25 * np.abs(2 * u - 1) ** 6, solid=False)          # cobbled, higher in the middle, with the river's silt left along both sides
        for i in range(15):
            for s in (-1, 1): m.box((L / 15 - .03, .2, .72), STN, STONE, .05, pos=(-L / 2 + (i + .5) * L / 15, .9, s * 2.35), solid=False)
        for s in (-1, 1): m.box((.62, 1.5, .80), STN, STONE, .05, pos=(-L / 2 - .1, .62, s * 2.35)); m.box((.74, .14, .92), STN2, STONE, .04, pos=(-L / 2 - .1, 1.42, s * 2.35), solid=False)
    return m


def plots():
    U, Q, Lw, K = UPPER, SQUARE, LOWER, QUAY
    return dict(
        upper=[
            dict(x=-30, z=-51, base=U, w=8, d=7, n=2, yaw=0, wall=OCHRE, shut=GREEN, seed=1, door=.3),
            dict(x=-20.6, z=-52, base=U, w=9, d=8, n=2, yaw=0, wall=CHALK, shut=BLUE, seed=2, door=.75, inside='school', door_color='#a4412f', roof=TERRA2, name='SCHOOL', holes=[(.7, .55, .13, 1)]),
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
            dict(x=-18.8, z=31.2, base=Lw, w=9, d=7, n=2, yaw=180, wall=CREAM, shut=BLUE, seed=31, door=.38, inside='blue', ad=pr.ad_bus, door_color=BLUE, holes=[(.6, .5, .14, 1)]),
            dict(x=-8.5, z=31.2, base=Lw, w=8.6, d=7, n=1, yaw=180, wall=OCHRE, shut=PLUM, seed=32, door=.6, holes=[(.5, .5, .24, -1)]),
            dict(x=2.4, z=31.2, base=Lw, w=9.6, d=7, n=2, yaw=180, wall=SAGE, shut=CHALK, seed=33, door=.4, inside='apothecary', ad=pr.ad_balsam, sign=sign_mortar, roof=TERRA2),
            dict(x=24, z=31.2, base=Lw, w=10, d=7, n=2, yaw=180, wall=CHALK, shut=GREEN, seed=34, door=.5),
            dict(x=35.4, z=31.2, base=Lw, w=9, d=7, n=1, yaw=180, wall=ROSE, shut=BLUE, seed=35, door=.5, ridge='z', door_color=GREEN)          # only one blue door on this street,
        ],
        west=[
            dict(x=-51.5, z=-44, base=float(hill(-44)) + .3, w=9, d=8, n=2, yaw=90, wall=CHALK, shut=GREEN, seed=40, door=.5),
            dict(x=-51.5, z=-33.5, base=float(hill(-33.5)) + .5, w=8.4, d=8, n=2, yaw=90, wall=ROSE, shut=BLUE, seed=41, door=.6, ridge='z'),
            dict(x=-51.5, z=-11.6, base=float(hill(-11.6)) + .2, w=8.6, d=8, n=2, yaw=90, wall=SAGE, shut=CHALK, seed=43, door=.5, balcony=True),
            dict(x=-51.5, z=0, base=float(hill(0)) + .2, w=9.4, d=8, n=3, yaw=90, wall=CREAM, shut=GREEN, seed=44, door=.4, roof=TERRA2),
            dict(x=-51.5, z=11.4, base=float(hill(11.4)) + .2, w=8.4, d=8, n=2, yaw=90, wall=SKY, shut=MUST, seed=45, door=.5, ridge='z'),
            dict(x=-51.5, z=22.4, base=float(hill(22.4)) + .2, w=9, d=8, n=2, yaw=90, wall=ROSE, shut=GREEN, seed=46, door=.5),
            dict(x=-51.5, z=33.4, base=float(hill(33.4)) + .5, w=8.6, d=8, n=2, yaw=90, wall=OCHRE, shut=BLUE, seed=47, door=.6, holes=[(.4, .5, .22, 1)]),
        ],
        quay=[dict(x=31, z=43.4, base=K, w=9, d=8, n=3, yaw=-90, wall=CREAM, shut=GREEN, seed=50, door=.5, inside='mill', roof=TERRA2)],
    )


def houses(which):
    m = Mesh(); K = QUAY
    for h in plots()[which]:
        with m.tag(f"house {which} {h['seed']}"): house(m, **h)
    if which == 'quay':
        with m.at((31.6, K + 1.86, 52.6)), m.tag('waterwheel'): pr.waterwheel(m, np.random.default_rng(9), R=4.4)          # it stands in the river, off the quay
        with m.at((31.6, K + 1.86, 47.9)), m.tag('millrace'): pr.millrace(m, np.random.default_rng(3), 6.07, 1.86, 2.35)
    return m


def lamp(m, *a):
    with m.tag('lamp'): lamp_post(m, *a)


def town_walls_foot(m):
    """What was put where: a trough under the spout, the bus stop, the cart that never got up the hill, whose boat goes where. On dice of its own."""
    r = np.random.default_rng(314)
    with m.at((21.7, SQUARE + .012, -22.34)), m.tag('trough'): places.trough(m, r)
    with m.at((21.05, SQUARE + .012, -21.72), yaw=25): pr.bucket(m, r)
    with m.at((18.05, UPPER + .01, -35.15), yaw=-90), m.tag('busstop'): places.busstop(m, r)
    with m.at((18.79, UPPER + 1.55, -34.10), yaw=-90): places.timetable(m, r)
    with m.at((18.42, UPPER + .012, -31.55), yaw=-84): furniture(m, 'crate', r, lid=True, s=.50)
    # the hill
    for i, z in enumerate((-31, -17, -2, 12)): lamp(m, -36.75, float(lies(-36.75, z)), z, i + 21)
    x, z = -37.35, -11.0; a = math.degrees(math.atan2(float(lies(x, z - 1)) - float(lies(x, z + 1)), 2))
    with m.at((x, float(lies(x, z)) + .012, z), yaw=180, pitch=-a), m.tag('cart'):
        j = len(m.P); pr.cart(m, r); pr.weather(m, j, .30)
        for i in range(j, len(m.P)):                          # its two legs, each down to the stones it stands on
            q = m.P[i]; e = np.ptp(q.reshape(-1, 3), axis=0); low = q[..., 1].min()
            if .5 < e[1] < .8 and max(e[0], e[2]) < .25: k = q[..., 1] < low + .05; q[k] += (0, float(lies(q[k][:, 0].mean(), q[k][:, 2].mean())) + .003 - low, 0); print('leg', e.round(2), float(lies(q[k][:, 0].mean(), q[k][:, 2].mean())) - low)
        with m.at((.16, .735, -.50), yaw=7): furniture(m, 'crate', r, lid=True, s=.52)
        with m.at((-.20, .735, .36), yaw=-22, roll=0): pr.basket(m, r, .22, .18)
        toppled(m, 'chair', .175, .768, -.395, 7, r, pitch=180)          # seat down on the crate, its back hanging in front. It all came this far
        for s_ in (-1, 1): m.box((.16, .17, .22), pr.tint(STN, r), STONE, .03, pos=(s_ * .65, .075, -.12 - .50), solid=False)          # a stone behind each wheel
    zb = -20.6; top = float(lies(-47.0, zb - 1.2)) + .05          # somewhere level to sit, by the dead tree
    for i in range(3): m.box((1.15, .9, .84), pr.tint(STN2, r, .9, 1.05), STONE, .03, pos=(-47.05, top - .45, zb + (i - 1) * .85))
    with m.at((-47.12, top, zb), yaw=90): furniture(m, 'bench', r)
    # the quay
    for x, name, c in ((-26.6, 'MARIGOLD', '#3b4b5e'), (-17.4, 'OLD TOM', '#33353a'), (-8.2, 'TWO SISTERS', '#6b352c'), (1.0, 'PATIENCE', '#2f5046')):
        with m.at((x, QUAY + 1.92, 36.1)), m.tag('boatname'): places.boatname(m, r, name, c)
    for x in (-18.35, -16.45):
        with m.at((x, QUAY + .012, 37.72), yaw=90 + r.normal(0, 3)), m.tag('trestle'): places.trestle(m, r)
    with m.at((-17.4, QUAY + .659, 37.72), yaw=89, pitch=-.78), m.tag('hull'): places.upturned(m, r, 4.2, 1.45, .58, '#4f7488', hull)
    for i, x in enumerate((-21.38, -21.13, -20.85)):
        with m.at((x, QUAY + .012, 36.66), pitch=-8.6 + r.normal(0, .5), roll=r.normal(0, 1.2), yaw=r.normal(0, 14)): pr.oar(m, r, c=[CHALK, '#4f7488', CHALK][i])
    with m.at((-15.75, QUAY + .015, 36.9)): pr.ropecoil(m, .24, 6, .015, r)


WORN = dict(barrel=.42, crate=.60, bench=.66, treebench=.66, chair=.55, wash_pole=.75)
def street():
    m = Mesh(); rng = np.random.default_rng(21)
    dead_tree(m, -19, SQUARE, 3.5, 1.55, 4, reach=.58)
    stand(m, 'treebench', -19, SQUARE, 3.5, 0, rng, 2.0)
    bandstand(m, 19.5, SQUARE, 3.6, rng)
    dead_tree(m, -51, float(hill(-22.6)) + .1, -22.6, 1.2, 9, reach=1.75, land=True)      # a gap in the west row, so the low sun gets into the hill
    def wedge(r0, r1, a, da, c, y=0.0):                   # a slab cut to fit a round, its edges worn over and let down into the ground
        c = np.asarray(rgb(c)) * rng.uniform(.82, 1.08); w = rng.uniform(0, 60); tilt = rng.normal(0, .0025, 2); g = .007; n = max(5, int(np.ceil((r0 + r1) / 2 * da / .16)) + 4)
        def knots(k, L): e = .016 / L; return np.concatenate([[0, e * .35, e], np.linspace(e, 1 - e, k - 3)[1:-1], [1 - e, 1 - e * .35, 1]])
        def f(u, v):
            ku = knots(7, r1 - r0); kv = knots(n + 1, (r0 + r1) / 2 * da); iu, iv = np.rint(u * 7).astype(int), np.rint(v * (n + 1)).astype(int); q, t = ku[iu], kv[iv]
            r = r0 + g + q * (r1 - r0 - 2 * g); side = np.minimum(np.minimum(iu, 7 - iu), np.minimum(iv, n + 1 - iv)); t = a + (t - .5) * (da - 2 * g / np.maximum(r, .12))
            P = np.stack([2 + r * np.cos(t), SQUARE + .016 + y + np.array([-.060, -.0045, 0, 0, 0, 0])[np.minimum(side, 5)] + (q - .5) * tilt[0] + (v - .5) * tilt[1], 1 + r * np.sin(t)], -1); P[..., 1] += .003 * (noise(P * (5, 0, 5) + w) - .5) * (side > 0); return P
        m.grid(lambda u, v: f(u, 1 - v), 7, n + 1, lambda V: c * (.86 + .26 * noise(V * 3.1 + w))[..., None], STONE, solid=False)
    for r0, r1, k, c in ((.05, .7, 4, STN), (.73, 1.7, 8, CREAM), (1.73, 2.1, 16, STN2), (4.3, 4.85, 32, STN), (4.88, 5.2, 48, CREAM), (9.1, 9.65, 64, STN)):   # paving round where the boat comes down
        for i in range(k): wedge(r0, r1, (i + .5) * 2 * math.pi / k, 2 * math.pi / k, c, rng.normal(0, .002))
    for i in range(16):                                      # spokes
        for j in range(3): wedge(2.13 + j * .72, 2.82 + j * .72, i * math.pi / 8, .16 + .012 * (i % 2), [CREAM, '#b9887a'][i % 2])
    for sx in (-1, 1):                                       # the cradle the ferry comes down in
        for z in (-.1, 2.1):
            m.box((.95, .1, .24), WOODD, WOOD, .015, pos=(2 + sx * .85, SQUARE + .07, z), solid=False); m.box((.16, .24, .2), WOODC, WOOD, .015, pos=(2 + sx * .92, SQUARE + .2, z), solid=False)
            with m.at((2 + sx * .82, SQUARE + .30, z), roll=sx * 50): m.box((.42, .07, .34), WOODL, WOOD, .015, solid=False)
    stand(m, 'well', 23.1, LOWER, 23, 0, rng)
    for i, (x, z) in enumerate([(-32, 13.2), (-6, 13.2), (8, 13.2), (30, 13.2), (30, -20), (-14, -8.5), (-33, -9)]): lamp(m, x, SQUARE, z, i)
    for i, (x, z) in enumerate([(-34, -38.2), (-14, -45.2), (5, -38.2), (28, -45.2), (42, -38.2)]): lamp(m, x, UPPER, z, i + 9)
    for i, (x, z) in enumerate([(-33, 19.4), (-13, 26.6), (8.6, 19.4), (30, 26.6)]): lamp(m, x, LOWER, z, i + 3)
    for i, (x, z) in enumerate([(-30, 37.8), (-8, 49), (20, 37.8)]): lamp(m, x, QUAY, z, i + 5)
    for x, z, yw, c in ((24.5, -20.75, 1, GREEN), (27.75, -20.7, -2, MUST), (-28, 9, 176, PLUM)): stand(m, 'stall', x, SQUARE, z, yw, rng, c)
    def scatter(kind, spots, y):
        for (x, z, yw) in spots:
            with m.at((x, y, z), yaw=yw): furniture(m, kind, rng)
    scatter('barrel', [(31.6, -8.6, 0), (30.9, -9.2, 30), (-30.6, -10, 0), (7.6, -11.6, 0)], SQUARE); scatter('crate', [(29.75, -21.6, 6), (19.95, -22.35, 12), (-26, 9.6, 8)], SQUARE); town_walls_foot(m)
    scatter('bench', [(-8, 14.4, 180), (3, 14.4, 180), (26, 14.4, 178)], SQUARE); scatter('bench', [(-24, -47, 0), (18.22, -33, -90)], UPPER); scatter('barrel', [(6.4, -46.85, 0), (-33.4, -46.5, 0), (27.6, -47.0, 0)], UPPER)
    scatter('crate', [(-23.6, 27, 5)], LOWER); scatter('barrel', [(-25.7, 27.0, 0)], LOWER)
    scatter('crate', [(-13.0, 47.8, 40), (-13.7, 46.0, 15), (-20.5, 36.62, 4)], QUAY); scatter('barrel', [(-16, 47.4, 0), (-15.3, 47.9, 0), (-13.95, 36.68, 0), (-13.22, 36.80, 0)], QUAY)
    own = np.random.default_rng(12)                          # one on another: its height matters
    with m.at((-14, QUAY, 47), yaw=5): furniture(m, 'crate', own, lid=True)
    with m.at((-13.95, QUAY + .639, 46.9), yaw=20): furniture(m, 'crate', own, lid=True)
    stand(m, 'cart', -2, SQUARE, 6.5, 35, rng); stand(m, 'sinker', .1, SQUARE, 4.75, 25, rng)
    # drowned boats on the quay side, a crane, mooring posts
    for (x, y, z, yw, rl, c) in ((-26, QUAY + .1, 45, 62, 24, BLUE), (4, RIVER + .2, 56.5, 100, -14, ROSE), (17, RIVER + .1, 58.5, 74, 20, SAGE), (-62, float(height(-62, 62)) + .2, 62, 30, 18, OCHRE)):
        j, pj = len(m.P), len(m.proxy)
        with m.at((x, y, z), yaw=yw, roll=rl): hull(m, 5.2, 1.7, .75, c, rng)
        V = np.concatenate([p.reshape(-1, 3) for p in m.P[j:]]); V = V[::7]; dy = (0, -np.quantile(V[:, 1] - (QUAY if y > QUAY else height(V[:, 0], V[:, 2])), .01), 0)       # resting on what's under it
        for i in range(j, len(m.P)): m.P[i] = m.P[i] + dy
        for _, q in m.proxy[pj:]: q[0] = q[0] + dy
    for x in np.arange(-32, 27, 5.9): stand(m, 'bollard', x, QUAY, 50.2, 0, rng)
    retaining(m, -36, 45, 51.0, RIVER - .6, QUAY, rng, parapet=False)
    x = -36.1                                                # big worn stones along the edge, over the joint between wall and street
    while x < 45:
        w = min(rng.uniform(1.05, 1.75), 45.1 - x)
        with m.at((x + w / 2, QUAY - .10 + rng.normal(0, .006), 50.52), yaw=rng.normal(0, .25)): m.box((w - .018, .32, 1.34), pr.tint(STN if rng.random() < .7 else STN2, rng, .84, 1.08), STONE, .045, solid=False)
        x += w
    stand(m, 'crane', -4, QUAY, 48.4, 20, rng)          # near enough the edge to swing out over a boat
    # washing lines along the lower street, under the wall, still up: a loop of cord over two pulleys at each end. Not across it: a Heron has to get by
    for no, x0, L in ((4, -31, 8.0), (6, -20.4, 8.2), (8, -9.6, 8.0)):
        with m.at((x0, 0, 19.7), yaw=90):
            for z in (0, L): stand(m, 'wash_pole', 0, LOWER, z, 0, rng, no=no + (z > 0))
            y = LOWER + 4.75 - .33 - .095; q = np.linspace(0, 1, 25); sag = lambda t: .62 * np.sin(t * np.pi)
            turn = np.linspace(-math.pi / 2, math.pi / 2, 9); ends = lambda s, z, e: np.stack([np.full(9, s * .25), y + .034 * np.sin(turn) * e, z + .034 * np.cos(turn) * e], 1)
            for s in (-1, 1): m.tube(np.concatenate([np.stack([np.full(25, s * .25), y - .034 - sag(q), L * q], 1)[1:-1], ends(s, L, 1), np.stack([np.full(25, s * .25), y + .034 - .93 * sag(q[::-1]), L * q[::-1]], 1)[1:-1], ends(s, 0, -1)]), .006, '#8a7a5c', CLOTH, 5, solid=False)
            t = .14; kinds = list(rng.permutation(['sheet', 'shirt', 'trousers', 'socks', 'shirt', 'sheet'])); cols = list(rng.permutation([CHALK, ROSE, SKY, MUST, CREAM, '#8fa0a8']))
            while kinds and t < .84:
                k, c = kinds.pop(), cols.pop(); w = {'sheet': rng.uniform(.8, 1.15), 'shirt': .5, 'trousers': .42, 'socks': .28}[k]; t += w / 2 / L
                with m.at((.25, y - .034 - float(sag(np.array(t))), L * t), yaw=90, roll=0):
                    slope = math.degrees(math.atan(.62 * math.pi * math.cos(t * math.pi) / L))
                    with m.at(roll=slope): pr.garment(m, k, c, rng, w)
                t += w / 2 / L + rng.uniform(.04, .09)
    worn = np.random.default_rng(8)
    for name, a, b in m.tags:                              # all of it has stood at the bottom of a lake: silvered, some more than some
        if name in WORN: pr.weather(m, a, WORN[name] + float(worn.uniform(-.12, .12)), end=b)
    underfoot.strew(m, lies)
    return m


def both(T):
    """Normals for leaves made with a front and a back: mostly up, but each a little its own way, or finish() would turn both to face the same side."""
    f = norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])); return np.repeat(norm(f * .7 + (0, 1, 0) * np.where(np.abs(f[:, 1:2]) > .5, .02, 1))[:, None], 3, 1)


def meadow():
    """Grass and flowers on the bank by the house: a piece of its own, so it isn't drawn from the town, or reflected."""
    m = Mesh(); rng = np.random.default_rng(77); m.solid = False
    # the bank by the house: tussocks, thicker away from the water, each blade arching over from its foot
    q = rng.uniform((-46, 0, -126), (46, 0, -90), (30000, 3)); q[:, 1] = lies(q[:, 0], q[:, 2]); near = np.hypot(q[:, 0] * .8, q[:, 2] + 94)
    thick = fbm(q * .30 + 2, 3) + .05 * np.clip(q[:, 1], 0, 3) - .10; q = q[(q[:, 1] > .35) & (thick + rng.normal(0, .030, len(q)) + .10 * (rng.random(len(q)) < .04) > .50) & ~((np.abs(q[:, 0]) < 4.2) & (q[:, 2] > -95.6)) & (rng.random(len(q)) < np.interp(near, [12, 40], [1, .45]))]
    k = 13; n = len(q) * k; size = np.repeat(rng.uniform(.65, 1.35, len(q)) * (.72 + .60 * smooth(.48, .66, fbm(q * .30 + 2, 3) + .05 * np.clip(q[:, 1], 0, 3) - .10)), k); a = rng.random(n) * 6.28; out = np.stack([np.cos(a), a * 0, np.sin(a)], 1); r = rng.random(n) ** .7
    b = np.repeat(q, k, 0) + out * (r * .07 * size)[:, None]; b[:, 1] = lies(b[:, 0], b[:, 2]) - .03; L = (rng.uniform(.17, .36, n) * size)[:, None]; w = np.stack([-out[:, 2], a * 0, out[:, 0]], 1) * rng.uniform(.0045, .0075, n)[:, None]
    lean = (.15 + r * rng.uniform(.3, 1.1, n))[:, None]; mid = b + out * L * lean * .33 + (0, 1, 0) * L * .62; tip = b + out * L * lean + (0, 1, 0) * L * (1 - .30 * lean)
    T = np.concatenate([np.stack([b - w, b + w, mid + w * .8], 1), np.stack([b - w, mid + w * .8, mid - w * .8], 1), np.stack([mid - w * .8, mid + w * .8, tip], 1)]); T = np.concatenate([T, T[:, ::-1]])
    dry = np.repeat(rng.random(len(q)), k) * .7 + rng.random(n) * .3; c = (rgb('#5f7f3c') + (rgb('#8a9648') - rgb('#5f7f3c')) * np.clip(dry * 2, 0, 1)[:, None] + (rgb('#c2a25c') - rgb('#8a9648')) * np.clip(dry * 2.6 - 1.5, 0, 1)[:, None]) * rng.uniform(.8, 1.12, (n, 1))
    C = np.concatenate([np.stack([c * .42, c * .42, c * .85], 1), np.stack([c * .42, c * .85, c * .85], 1), np.stack([c * .85, c * .85, c * 1.2], 1)]); C = np.concatenate([C, C[:, ::-1]])
    m.tris(T, both(T), '#d9a441', WEED, solid=False); m.C[-1] = C
    # what still flowers in October, each kind in drifts of its own: yarrow, meadow saffron, hawkbit, and the brown heads of knapweed
    for k, (c, r0, h0) in enumerate((('#f2ead2', .021, .30), ('#c79ad0', .034, .13), ('#a9793f', .015, .40), ('#e6bb3c', .019, .22))):
        q = rng.uniform((-40, 0, -122), (40, 0, -90), (9000, 3)); q[:, 1] = lies(q[:, 0], q[:, 2]); q = q[(q[:, 1] > .5) & (fbm(q * .22 + 9 * k, 2) + rng.normal(0, .045, len(q)) > .57) & ~((np.abs(q[:, 0]) < 4.4) & (q[:, 2] > -95.8)) & ~((np.abs(q[:, 0] - 4.8) < .75) & (q[:, 2] > -100.2))][:520]; n = len(q)
        h = rng.uniform(.7, 1.25, n)[:, None] * h0; a = rng.random(n) * 6.28; top = q + np.stack([np.cos(a) * .05, h[:, 0], np.sin(a) * .05], 1); w = np.stack([-np.sin(a), a * 0, np.cos(a)], 1) * .003
        S = np.stack([q - w, q + w, top], 1); S = np.concatenate([S, S[:, ::-1]]); m.tris(S, both(S), '#6f8442', WEED, solid=False)
        up = norm(np.stack([np.cos(a) * .35, np.ones(n), np.sin(a) * .35], 1)); e0 = norm(np.cross(up, [[1., 0, .2]])); e1 = np.cross(up, e0); R = (r0 * rng.uniform(.8, 1.3, n))[:, None]; P = []; K = []
        for j in range(5):
            u, v = j * 1.2566, (j + 1) * 1.2566; mid = (u + v) / 2; tip = lambda t, l, y: top + (e0 * math.cos(t) + e1 * math.sin(t)) * R * l + up * R * y
            P += [np.stack([top, tip(u + .12, .72, .16), tip(mid, 1.12, .34)], 1), np.stack([top, tip(mid, 1.12, .34), tip(v - .12, .72, .16)], 1)]; K += [np.stack([np.broadcast_to(rgb(c) * .72, (n, 3)), np.broadcast_to(rgb(c), (n, 3)), np.broadcast_to(rgb(c), (n, 3))], 1)] * 2
        P, K = np.concatenate(P), np.concatenate(K); P = np.concatenate([P, P[:, ::-1]]); m.tris(P, both(P), c, WEED, solid=False); m.C[-1] = np.concatenate([K, K[:, ::-1]])
    return m


def drystone(m, A, B, rng, high=.95, thick=.62, step=1.25, gone=.16, cope=False, prof=None, batter=(1.25, .62)):
    """A field wall from A to B (x, z) over the ground, years after anyone last put a stone back."""
    A, B = np.asarray(A, float), np.asarray(B, float); n = max(2, int(np.linalg.norm(B - A) / step)); t = np.linspace(0, 1, n + 1)[:, None]; q = A + (B - A) * t; side = np.array([-(B - A)[1], (B - A)[0]]) / np.linalg.norm(B - A)
    q = q + side * ((fbm(np.stack([q[:, 0] * .11, q[:, 0] * 0 + 3, q[:, 1] * .11], 1)) - .5) * 1.6)[:, None]
    f = fbm(np.stack([q[:, 0] * .16, q[:, 0] * 0 + 21, q[:, 1] * .16], 1), 3); h = high * np.clip((f - gone) * 3.4, .10, 1) + rng.uniform(-.13, .10, n + 1) * (1 if high > 1.5 else .35); h = np.maximum(np.round(h / .16) * .16 if high > 1.5 else h, .08); w = thick / 2 * (1.5 - .5 * h / high); y = lies(q[:, 0], q[:, 1]); laid = np.abs(q[:, 0]).min() < 99 and q[:, 1].min() < 112
    if prof: h = prof(t[:, 0] * np.linalg.norm(B - A)); w = w * 0 + thick / 2
    ring = lambda k, up: np.stack([q[:, 0] + side[0] * k, y + up, q[:, 1] + side[1] * k], 1)
    j = lambda e: rng.uniform(-e, e, n + 1) * .35; R = [ring(-w * batter[0] + j(.05), -.35), ring(-w + j(.06), h * .55), ring(-w * batter[1] + j(.05), h + j(.05)), ring(w * batter[1] + j(.05), h + j(.05)), ring(w + j(.06), h * .55), ring(w * batter[0] + j(.05), -.35)]
    P = []
    for a, b in zip(R, R[1:]): P += [np.stack([a[:-1], b[:-1], b[1:]], 1), np.stack([a[:-1], b[1:], a[1:]], 1)]
    P = np.concatenate(P); N = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); mid = np.stack([np.interp(P.mean(1) @ [B[0] - A[0], 0, B[1] - A[1]], q @ (B - A), v) for v in (q[:, 0], y, q[:, 1])], 1); turn = np.sum(N * (P.mean(1) - mid), 1) < 0
    V = np.repeat(norm(N)[:, None], 3, 1); V[turn] *= -1
    for s in (0, 1, 3, 4):                                       # its faces are laid to a line, not folded: light runs along them
        a, b = slice(2 * s * n, (2 * s + 1) * n), slice((2 * s + 1) * n, (2 * s + 2) * n); g = V[a, 0] + V[b, 0]; e = np.vstack([g[:1], g]) + np.vstack([g, g[-1:]]); e = norm(e); V[a] = np.stack([e[:-1], e[:-1], e[1:]], 1); V[b] = np.stack([e[:-1], e[1:], e[1:]], 1)
    P[turn] = P[turn][:, ::-1]; V[turn] = V[turn][:, ::-1]; run = lambda P: -1 - (P[..., 0] * (B - A)[0] + P[..., 2] * (B - A)[1] - A @ (B - A)) / np.linalg.norm(B - A) - (A[0] * 1.7 + A[1]) % 9; m.tris(P, V, rgb('#91866d') * (.60 if laid else 1), ASHLAR, run(P), solid=bool(q[:, 1].min() < 95)); m.tags.append(('shades', len(m.P) - 1, len(m.P))); m.C[-1] = m.C[-1] * np.repeat(np.tile(rng.uniform(.88, 1.10, n), len(P) // n), 3).reshape(-1, 3, 1)
    for k, d in ((0, -1), (-1, 1)):                              # its two ends
        E = np.array([[R[0][k], R[i][k], R[i + 1][k]] for i in range(1, 5)]); o = np.array([(B - A)[0], 0, (B - A)[1]]) * d / np.linalg.norm(B - A); turn = np.cross(E[:, 1] - E[:, 0], E[:, 2] - E[:, 0]) @ o < 0; E[turn] = E[turn][:, ::-1]; m.tris(E, np.broadcast_to(o, E.shape), rgb('#91866d') * (.60 if laid else 1), ASHLAR, -2 - E[..., 0] * side[0] - E[..., 2] * side[1] + side @ A, solid=False)
    if not laid: return
    # near enough to put a hand on: it is built, stone by stone
    r2 = np.random.default_rng(int(abs(A[0] * 131 + A[1] * 17)) + 5); L = float(np.linalg.norm(B - A)); S3 = np.array([side[0], 0, side[1]]); along = norm(np.array([(B - A)[0], 0, (B - A)[1]])); ss = t[:, 0] * L; of = lambda s, v: np.interp(s, ss, v)
    for k in (-1, 1):
        def at(s, u):
            H, W = of(s, h), of(s, w); lat = np.where(u < H * .55, W * (batter[0] + (1 - batter[0]) * (u + .35) / (H * .55 + .35)), W * (1 - (1 - batter[1]) * (u / np.maximum(H, .05) - .55) / .45)); lift = np.where(u < H * .55, .10, .22) if high < 1.5 else .03
            return np.stack([of(s, q[:, 0]) + side[0] * k * lat, of(s, y) + u, of(s, q[:, 1]) + side[1] * k * lat], 1), norm(S3 * k + np.array([0, 1, 0]) * np.reshape(lift, (-1, 1)))
        fields.face(m, L, at, lambda s: of(s, h), r2, 1.12 if high < 1.5 else 1.25)
    C, X, Y, Z, E = [], [], [], [], []; s = r2.uniform(0, .1)
    while s < L - .05:                                       # stones on edge along the top, leaning on one another, where they haven't been knocked off
        d = r2.uniform(.12, .26); H, W = float(of(s, h)), float(of(s, w)) * batter[1]; u = r2.uniform(.17, .30); a = r2.normal(.16, .12); b = r2.normal(0, .10)
        if cope and H > high * .55 and r2.random() < .92 or H > .2 and r2.random() < .72: Yy = norm(np.array([0, 1, 0]) + along * a + S3 * r2.normal(0, .07)); Xx = norm(S3 + along * b - Yy * (S3 @ Yy)); C.append((float(of(s, q[:, 0])), float(of(s, y)) + H + u * .32, float(of(s, q[:, 1])))); X.append(Xx); Y.append(Yy); Z.append(np.cross(Xx, Yy)); E.append((2 * W + r2.uniform(.04, .16), u, d))
        elif H > .12: d = max(d, .19); Xx = norm(S3 + along * b); C.append((float(of(s, q[:, 0])), float(of(s, y)) + H + .005, float(of(s, q[:, 1])))); X.append(Xx); Y.append(norm(np.array([0, 1, 0]) + along * a * .4)); Z.append(np.cross(Xx, Y[-1])); E.append((2 * W + .05, .13, d * 1.04))          # where that's gone you see the flat ones it stood on
        s += d * r2.uniform(.90, 1.08) + (r2.uniform(.2, .9) if r2.random() < .05 else 0)
    for e, d in ((0, 1), (n, -1)):                           # through stones up either end
        u = 0.0
        while u < h[e] - .08 and high < 1.5: g = min(r2.uniform(.16, .28), h[e] - u + .02); W = w[e] * np.interp(u / h[e], [0, .55, 1], [batter[0], 1, batter[1]]); C.append((q[e, 0] + along[0] * d * .13, y[e] + u + g / 2, q[e, 1] + along[2] * d * .13)); X.append(S3); Y.append((0, 1, 0)); Z.append(np.cross(S3, (0, 1, 0))); E.append((2 * W + .07, g - .012, .34)); u += g
    if C: fields.lumps(m, *(np.array(v, float) for v in (C, X, Y, Z, E)), fields.tones(r2, len(C), 1.06), r2, .10)
    lost = np.clip(high * .92 - h, 0, None); k = int(min(np.trapezoid(lost, ss) * 7, L * 6)) + int(L * .35)          # and what is off it lies at its foot
    if k and high < 1.5: s = np.interp(r2.random(k), np.linspace(0, 1, n + 1), np.interp(np.linspace(0, 1, n + 1), np.r_[0, np.cumsum(lost[1:] + lost[:-1] + .06)] / (lost[1:] + lost[:-1] + .06).sum(), ss)); o = (of(s, w) * 1.2 + np.abs(r2.normal(0, .42, k)) + .05) * r2.choice([-1, 1], k); fields.fallen(m, of(s, q[:, 0]) + side[0] * o, of(s, q[:, 1]) + side[1] * o, lies, r2)


def farm(m):
    """What the lake took besides the town: the fields went on down to the river, with walls round them, an orchard, and two barns."""
    rng = np.random.default_rng(1907); at = lambda a, b: np.array([a * .93 - b * .37, b * .93 + a * .37]); rows = lambda v: (v * .618) % 1          # in step with fields() in the shader
    ends, posts = [], []
    def wall_(p, q):
        if p[1] < 215 and (p[0] + 41) * (q[0] + 41) < 0 and abs(q[0] - p[0]) > 8:          # a gateway where the road over the bridge goes through
            e = (q - p) / abs(q[0] - p[0]); c = p + e * abs(p[0] + 41)
            for a, b in ((p, c - e * 1.9), (c + e * 1.9, q)): wall_(a, b)
            for s in (-1, 1):                         # a post only where there's a wall for it to end
                g = c + e * s * 1.60; g = g + np.array([-e[1], e[0]]) * (float(fbm(np.array([[g[0] * .11, 3, g[1] * .11]]))[0]) - .5) * 1.6          # in line with the wall, which wanders
                if not any(np.hypot(*(w - g)) < 1.2 for w in ends) or any(np.hypot(*(w - g)) < 1.5 for w in posts): continue
                posts.append(g)
                fields.post(m, g[0], g[1], lies, e * s, 1.65, hung=s > 0)
            return
        for k in range(k_ := max(1, int(np.linalg.norm(q - p) / 11))):
            u, v = p + (q - p) * k / k_, p + (q - p) * (k + 1.02) / k_; c = (u + v) / 2; y = float(height(*c))
            if 73 < min(u[1], v[1]) and -200 < c[0] < 215 and y < -.5 and rng.random() > .05 and min(float(height(*u)), float(height(*v))) > -26.9: ends.extend((u, v)); drystone(m, u, v, rng, 1.0 if c[1] < 130 else 1.25, step=.62 if c[1] < 105 else 1.1 if c[1] < 135 else 2.2, cope=bool(c[1] < 108 and abs(c[0]) < 80))
    for v in range(-5, 3):
        for u in range(-6, 9):
            wall_(at((u - rows(v)) * 44, (v + 6) * 30), at((u + 1 - rows(v)) * 44, (v + 6) * 30)); wall_(at((u - rows(v)) * 44, (v + 6) * 30), at((u - rows(v)) * 44, (v + 7) * 30))
            if ((u * .381) % 1 * 1 + (v * .729) % 1) % 1 > .30: continue
            for a in np.arange(4, 42, 6.4):              # an orchard, sawn off before the water came
                for b in np.arange(4, 28, 6.0):
                    x, z = at((u - rows(v)) * 44 + a + rng.normal(0, .25), (v + 6) * 30 + b + rng.normal(0, .25)); y = float(lies(x, z))
                    if z < 76 or abs(x) > 190 or y > -1 or rng.random() < .16: continue
                    r = rng.uniform(.17, .30); h = rng.uniform(.35, .8)
                    with m.at((x, y - .1, z), yaw=rng.uniform(0, 360), pitch=rng.normal(0, 5)): m.lathe([(r * 1.9, 0), (r * 1.25, .16), (r, .34), (r * .96, h), (0, h + .02)], rgb('#6f6352') * rng.uniform(.8, 1.15), DEAD, 9, solid=False)
    r2 = np.random.default_rng(1911)                         # and beside the town, up the slope: long walls down the hill and short ones across it
    TRACKS = {67: (22.3, -40.8), 97: (17.9, -37.8), 134: (18.3, -38.1), 178: (13.4, -34.6)}
    for xs in ((67, 97, 134, 178), (-74, -104, -142, -186)):
        for a, b in zip(xs, xs[1:] + (None,)):
            for z0, z1 in zip((-62, -34, -4, 24), (-34, -4, 24, 50)):
                for p, q in (((a, z0), (a + r2.normal(0, 2), z1)), ((a, z0), (b, z0 + r2.normal(0, 2)) if b else None)):
                    if q is None or r2.random() < .14: continue
                    p, q = np.array(p, float), np.array(q, float); runs = [(p, q)]
                    for g in TRACKS.get(a, ()):
                        if not (p[0] == a and abs(q[0] - a) < 9 and z0 < g < z1 and q[1] > p[1]): continue
                        u = (g - z0) / (z1 - z0); c = p + (q - p) * u; e = norm(q - p); runs = [(p, c - e * 1.9), (c + e * 1.9, q)]
                        for s in (-1, 1):
                            o = c + e * s * 1.60; o = o + np.array([-e[1], e[0]]) * (float(fbm(np.array([[o[0] * .11, 3, o[1] * .11]]))[0]) - .5) * 1.6
                            fields.post(m, o[0], o[1], lies, e * s, 1.5, hung=s > 0)
                    for p, q in runs:
                        if np.linalg.norm(q - p) < 1.5: continue
                        k_ = max(1, int(np.linalg.norm(q - p) / 13))
                        for k in range(k_): drystone(m, p + (q - p) * k / k_, p + (q - p) * (k + 1.02 * (k < k_ - 1) + (k == k_ - 1)) / k_, r2, 1.05, step=1.1 if abs(a) < 80 else 2.0)
    for x, z, w, d, yaw in ((34, 92, 9, 5.5, 14), (-60, 121, 11, 6, -20)): barn(m, x, z, w, d, yaw, np.random.default_rng(int(w * 7)))


def barn(m, x, z, w, d, yaw, rng):
    """One gable still up to its point, a cart door with nothing over it but half its lintel, and the rest coming down stone by stone."""
    a = math.radians(yaw); ex, ez = np.array([math.cos(a), -math.sin(a)]), np.array([math.sin(a), math.cos(a)]); g = lambda u, v: np.array([x, z]) + ex * u + ez * v; H = 2.45; seed = rng.uniform(0, 90)
    rag = lambda s, k: np.round((noise(np.stack([s * 1.1 + seed, s * 0 + k, s * 0], -1)) - .5) * .8 / .17) * .17; hollow = lambda s, c, wide, deep: np.exp(-((s - c) / wide) ** 2) * deep
    gable = lambda s: H + np.clip(d / 2 - np.abs(s - d / 2), 0, 9) * .80 + rag(s, 1) * .35 - hollow(s, d * .06, .9, 1.0)
    low = lambda s: np.clip(H * .95 - hollow(s, d * .55, 1.5, 1.7) + rag(s, 5), .3, 9)
    door = 1.25; D = w / 2 - door
    for p, q, prof in ((g(-w / 2, d / 2), g(-door, d / 2), lambda s: np.clip(H - .2 - hollow(s, D * .35, 1.0, .9) + rag(s, 9) * (s < D - .5), .4, 9)), (g(door, d / 2), g(w / 2, d / 2), lambda s: np.clip(H - hollow(s, D * .62, .8, 1.5) + rag(s, 13) * (s > .5), .4, 9)), (g(w / 2, d / 2), g(w / 2, -d / 2), gable), (g(w / 2, -d / 2), g(-w / 2, -d / 2), lambda s: np.clip(H - hollow(s, w * .55, 1.7, 1.9) + rag(s, 17), .3, 9)), (g(-w / 2, -d / 2), g(-w / 2, d / 2), low)): drystone(m, p, q, rng, H, .56, .42, prof=prof, batter=(1.06, .96))
    at = lambda u, v: float(lies(*g(u, v)))
    for u, v, h, e0, e1 in ((-w / 2, d / 2, 2.0, ex, -ez), (w / 2, d / 2, 2.2, -ex, -ez), (w / 2, -d / 2, 2.4, -ex, ez), (-w / 2, -d / 2, 1.5, ex, ez), (-door, d / 2, 2.05, -ex, -ez), (door, d / 2, 2.3, ex, -ez)):
        o = g(u, v) - (e0 + e1) * .30 if abs(u) > door else g(u, v) - e0 * .02 - e1 * .31; fields.quoins(m, o[0], o[1], at(u, v) - .15, h, e0, e1 * (1 if abs(u) > door else .99), rng)
    a_, b_ = g(door + .1, d / 2), g(-door * .35, d / 2 + 1.1); pa, pb = np.array([a_[0], at(door, d / 2) + 2.20, a_[1]]), np.array([b_[0], float(lies(*b_)) + .08, b_[1]]); c = pb - pa; L = np.linalg.norm(c)          # one end of the lintel is still where it was put
    with m.at((pa + pb) / 2, yaw=math.degrees(math.atan2(-c[2], c[0])), roll=math.degrees(math.asin(c[1] / L))): m.box((L + .2, .22, .26), '#6b5d4c', DEAD, .02)
    for v in (-d * .30, -d * .04, d * .23):                       # what the loft was laid on
        o = g(w / 2 - .52, v)
        with m.at((o[0], at(w / 2, v) + 2.22, o[1]), yaw=yaw, roll=rng.normal(0, 3)): m.box((rng.uniform(.5, 1.0), .17, .15), '#5d5042', DEAD, .012, solid=False)
    o = g(w * .12, -d * .12); q = g(w * .36, d * .16); e = np.array([q[0] - o[0], 0, q[1] - o[1]]); y0, y1 = (float(lies(*k)) + .10 for k in (o, q))          # and one of them that came down
    with m.at(((o[0] + q[0]) / 2, (y0 + y1) / 2, (o[1] + q[1]) / 2), yaw=math.degrees(math.atan2(-e[2], e[0])), roll=math.degrees(math.atan2(y1 - y0, np.hypot(e[0], e[2])))): m.box((3.6, .17, .15), '#5d5042', DEAD, .012, solid=False)
    U, V, up = [], [], []
    for u, v, n, r in ((w * -.05, -d / 2 + .1, 95, 1.0), (-w / 2, d * .05, 75, .9), (w * .32, d / 2, 60, .7), (w / 2 - .9, -d * .1, 26, .7)): r_ = r * np.abs(rng.normal(0, .75, n)); t = rng.random(n) * 6.28; U += list(u + r_ * np.cos(t)); V += list(v + r_ * np.sin(t)); up += list(np.clip(.42 * r - r_ * .34, 0, 1) * rng.random(n))
    o = np.array([g(u, v) for u, v in zip(U, V)]); fields.fallen(m, o[:, 0], o[:, 1], lies, rng, (.14, .42), np.array(up))


def woods(m, rng, kinds, cols):
    """The far side's trees: thick woods on the heights and down the gullies, a few left standing in the fields. Each crown is a lumpy dome; from here nobody can see a trunk."""
    gx, gz = np.meshgrid(np.arange(-370, 340, 5.0), np.arange(212, 372, 5.0)); x, z = gx.ravel() + rng.uniform(-2.2, 2.2, gx.size), gz.ravel() + rng.uniform(-2.2, 2.2, gx.size); y = height(x, z)
    thick = fbm(np.stack([x * .013 + 3, x * 0 + 1, z * .019], -1)) + .16 * smooth(262, 330, z) - .05
    keep = (y > 1.6) & ((thick > .555) | (rng.random(len(x)) < .012)); x, z = x[keep], z[keep]; y = lies(x, z); n = len(x); k = kinds(x, z); tall = rng.random(n) < np.where(k == 3, .75, .06)
    nu, nv = 8, 5; u, v = np.meshgrid(np.arange(nu + 1) / nu * 2 * math.pi, np.linspace(-.28, 1, nv + 1) * math.pi / 2, indexing='ij'); d = np.stack([np.cos(u) * np.cos(v), np.sin(v), np.sin(u) * np.cos(v)], -1)          # one dome, for all of them
    s = rng.uniform(2.9, 4.6, n) * np.where(tall, .72, 1); up = s * np.where(tall, rng.uniform(2.3, 3.2, n), rng.uniform(.95, 1.35, n)); lump = 1 + .56 * (noise((d[None] * 2.3 + rng.uniform(0, 90, (n, 1, 1, 3))).reshape(-1, 3)).reshape(n, nu + 1, nv + 1) - .5); lump[:, -1] = lump[:, 0]
    r = np.where(tall[:, None, None], (1 - .55 * np.clip(d[None, ..., 1], 0, 1)), 1) * lump; V = np.stack([x[:, None, None] + d[None, ..., 0] * r * s[:, None, None], y[:, None, None] + s[:, None, None] * .55 + d[None, ..., 1] * lump * up[:, None, None], z[:, None, None] + d[None, ..., 2] * r * s[:, None, None]], -1)
    N = norm(d[None] * np.stack([1 / s, 1 / up, 1 / s], -1)[:, None, None]); base = np.array([rgb(cols[a][int(b)]) for a, b in zip(k, rng.integers(0, 3, n))]) * rng.uniform(.80, 1.10, n)[:, None]
    red = (base[:, 0] > base[:, 1] * 1.9) & (np.random.default_rng(12).random(n) < .30); near = [np.asarray(q) for q in cKDTree(np.c_[x, z]).query_ball_point(np.c_[x, z], 24.)]; base = np.where(red[:, None], base, base * .34 + .66 * np.array([base[q].mean(0) for q in near]))          # a wood turns together, slope by slope, and here and there one tree is ahead of it
    C = base[:, None, None] * (.30 + .78 * np.clip(d[None, ..., 1:2] * .8 + .25 + .5 * (lump[..., None] - 1), 0, 1))
    cut = lambda A: np.concatenate([np.stack([A[:, :-1, :-1], A[:, 1:, 1:], A[:, 1:, :-1]], 3), np.stack([A[:, :-1, :-1], A[:, :-1, 1:], A[:, 1:, 1:]], 3)]).reshape(-1, 3, 3)
    m.tris(cut(V), cut(N), '#7f8c45', WEED, solid=False); m.C[-1] = cut(C); print('woods', n, 'trees', len(m.P[-1]))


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
                j = len(m.P) - 1; o = np.array((x, float(height(x, z)), z)); q = (m.P[j] - o) * (s * 2.5, s * 1.1, s * 1.05); e = (.93, .37) if along else (-.37, .93); q = q * (1 + .5 * (noise(q * .9 + o) - .5))[..., None]; m.P[j] = o + np.stack([q[..., 0] * e[0] - q[..., 2] * e[1], q[..., 1], q[..., 0] * e[1] + q[..., 2] * e[0]], -1); n_ = m.N[j]; m.N[j] = norm(np.stack([n_[..., 0] * e[0] * .5 - n_[..., 2] * e[1], n_[..., 1], n_[..., 0] * e[1] * .5 + n_[..., 2] * e[0]], -1))          # a hedge grown out, not a row of bushes: each runs into the next
    kinds = lambda x, z: np.clip(((fbm(np.stack([x * .021 + 50, x * 0, z * .026], -1)) - .30) * 10 + .7 * (rng.random(np.shape(x)) - .5)).astype(int), 0, 3)          # like grows with like
    fits = lambda x, z: float(height(x, z)) >= 1.2 and not (abs(x) < 13 and -130 < z < -80) and abs(x) < 262 and -152 < z < -84; put_ = []
    for _ in range(330):                                     # our side: in clumps, the old ones in the middle and their seedlings round the edge; and a few on their own
        cx, cz = rng.uniform(-255, 255), rng.uniform(-150, -86)
        if fbm(np.array([[cx * .03, 1, cz * .03]]))[0] < .50: continue
        alone = rng.random() < .22; n = 1 if alone else int(rng.integers(4, 11)); wide = rng.uniform(3.2, 5.4); c0 = int(kinds(np.array(cx), np.array(cz)))
        for k in range(n):
            r = 0 if k == 0 else wide * math.sqrt(k / 3) * rng.uniform(.75, 1.2); a = k * 2.4 + rng.normal(0, .5); x, z = cx + r * math.cos(a), cz + r * math.sin(a) * .8; s = rng.uniform(1.35, 1.75) if alone or k == 0 else float(np.interp(r, [0, wide * 1.9], [1.55, .70])) * rng.uniform(.88, 1.15)
            if not fits(x, z) or any((x - q[0]) ** 2 + (z - q[1]) ** 2 < (1.75 * (s + q[2]) / 2 * 1.35) ** 2 for q in put_): continue
            put_.append((x, z, s, c0 if rng.random() < .8 else int(rng.integers(4)), r > wide))
    by_us = sorted(math.hypot(q[0], q[1] + 97) for q in put_)[12]          # leaf by leaf for the dozen by the house
    for i, (x, z, s, c, edge) in enumerate(put_):
        far_, tall = math.hypot(max(abs(x) - 93, 0), max(-123 - z, 0)), rng.random() < (.30 if edge else .15); g = float(lies(x, z))          # you can walk to 93 either way, and up to -123
        leaf_tree(m, x, g, z, s, i, [gold, olive, gold if tall else rust, olive][c], tall, 0 if far_ > 24 else 3 if math.hypot(x, z + 97) < by_us else 2 if math.hypot(x, z + 97) < 34 else 1, ('birch', 'oak', 'cherry', 'oak')[c], None if far_ > 24 else lambda X, Z, g=g: lies(X, Z) - g, far_ < 5)
    print('near trees', len(put_), 'close', sum(math.hypot(q[0], q[1] + 97) < 36 for q in put_), 'middling', sum(abs(q[0]) < 48 and q[1] > -128 for q in put_))
    fields.reeds(m, lies, np.random.default_rng(58))
    woods(m, rng, kinds, [gold, olive, rust, olive])
    m.solid = True
    # far cottages, in three hamlets; five of them are the people you write to
    homes = []
    for i in range(17):
        x0, k = ((-132, i), (28, i - 6), (128, i - 12))[(i > 5) + (i > 11)]; x = x0 + (k // 2) * 23 + (k % 2) * 11.5 + rng.uniform(-3, 3); z = 226 + (k % 2) * 15 + rng.uniform(-3, 4); x, z = x + 2.6 * math.sin(i * 2.4), z + 4.5 * math.sin(i * 1.7 + 1)
        for _ in range(20): z += 2 * (float(lies(x, z - 4)) < 1.2)          # clear of a full lake
        y = float(lies(x, z - 3.9)) + .05                       # level with the ground at the door, and dug in behind
        with m.at((x, y + .15, z), yaw=180 + rng.uniform(-24, 24) + 26 * math.sin(i * 2.9), scale=(1.25, 1.08, 1.42, 1.16, 1.32)[i % 5]): dam.cottage(m, i, rng, homes, lies)
    MARKS['homes'] = homes; farm(m); gx, gz = np.meshgrid(np.arange(-60, 61), np.arange(-62, 63)); MARKS['mud'] = [''.join('10'[int(v)] for v in r) for r in paved(gx, gz) >= .3]          # where a foot sinks in
    dam.build(m, rng, dial, MARKS)
    return m


def boards(m, a, b, c, d, n, rng, color=WOODC, back=.010):
    """n thin boards over the slope a-b to d-c, seen from the side their corners go round anticlockwise."""
    a, b, c, d = (np.asarray(q, float) for q in (a, b, c, d)); N = norm(np.cross(b - a, d - a))
    for i in range(max(1, round(np.linalg.norm(d - a) / .8)) if back > .02 else 1):          # dark behind the joints. A roof sags, so there it goes board by board and well behind, or it finds its way through
        k = max(1, round(np.linalg.norm(d - a) / .8)) if back > .02 else 1; p, q = ((a + (d - a) * t - N * back, b + (c - b) * t - N * back) for t in (i / k, (i + 1) / k)); m.quad(p[0], p[1], q[1], q[0], '#17110c', PLAIN, N, solid=False)
    for i in range(n):
        g = .010 / np.linalg.norm(d - a); u, v = i / n + g / 2, (i + 1) / n - g / 2; L = lambda t: (a + (d - a) * t, b + (c - b) * t); p, q = L(u), L(v)
        m.quad(p[0], p[1], q[1], q[0], pr.tint(color, rng, .8, 1.15), WOOD, N, solid=False)


def tiled(m, kind, W, D, y):
    """A floor of fired tiles on a bed of lime. The bakery's are square, red, and worn pale where the baker stood; the apothecary's are eight-sided, with a small dark one at each corner and a border. A few are cracked, a few have come up."""
    g = np.random.default_rng(len(kind)); s = .200 if kind == 'bakery' else .235; b = 0 if kind == 'bakery' else .53; w, d = W - 2 * b, D - 2 * b; nx, nz = round(w / s), round(d / s); X, Z = np.meshgrid((np.arange(nx) + .5) / nx * w - w / 2, (np.arange(nz) + .5) / nz * d - d / 2, indexing='ij'); hx, hz, up = w / nx / 2, d / nz / 2, np.array((0, 1., 0))
    n = X.size; C = np.stack([X.ravel(), y + g.uniform(-.0022, .0012, n), Z.ravel()], 1); lost = fbm(C * 1.7 + 11) + g.random(n) * .12; lost = lost > np.quantile(lost, .982)
    trod = np.clip(1 - np.hypot(C[:, 0] / (w * .36), C[:, 2] / (d * .36)), 0, 1)
    base = np.array([rgb(q) for q in (('#9c644c', '#8d5640', '#a6715a', '#845243') if kind == 'bakery' else ('#d9cfb4', '#e2d9c0', '#cec3a6'))])
    col = base[g.integers(len(base), size=n)] * g.uniform(.84, 1.10, n)[:, None] * (1 + .16 * trod[:, None])
    def lay(at, ring, c, crack=None):                        # flat tiles, all the one shape: a fan from the first corner
        q = at[:, None] + ring[None]; k = len(ring); P = np.concatenate([q[:, (0, i, i + 1)] for i in range(1, k - 1)]); m.tris(P, np.broadcast_to(up, P.shape), np.repeat(np.tile(c, (k - 2, 1))[:, None], 3, 1), STONE, solid=False)
    j = .0035
    if kind == 'bakery':
        ring = np.array([(-hx + j, 0, hz - j), (hx - j, 0, hz - j), (hx - j, 0, -hz + j), (-hx + j, 0, -hz + j)]); broke = ~lost & (g.random(n) < .035); lay(C[~lost & ~broke], ring, col[~lost & ~broke])
        for c, k in zip(C[broke], col[broke]):               # in two, along a line of its own
            a, e = g.uniform(-.6, .6, 2) * hx; lay(c[None], np.array([(-hx + j, 0, hz - j), (a - .002, 0, hz - j), (e - .002, 0, -hz + j), (-hx + j, 0, -hz + j)]), k[None]); lay(c[None] - (0, .0016, 0), np.array([(a + .002, 0, hz - j), (hx - j, 0, hz - j), (hx - j, 0, -hz + j), (e + .002, 0, -hz + j)]), k[None] * .94)
        return
    e = .075; ring = np.array([(-hx + e, 0, hz - j), (hx - e, 0, hz - j), (hx - j, 0, hz - e), (hx - j, 0, -hz + e), (hx - e, 0, -hz + j), (-hx + e, 0, -hz + j), (-hx + j, 0, -hz + e), (-hx + j, 0, hz - e)]); lay(C[~lost], ring, col[~lost])
    q = np.stack(np.meshgrid(np.arange(1, nx) / nx * w - w / 2, np.arange(1, nz) / nz * d - d / 2, indexing='ij'), -1).reshape(-1, 2); q = q[g.random(len(q)) > .02]; r_ = e - .007; lay(np.stack([q[:, 0], y + g.uniform(-.002, .001, len(q)), q[:, 1]], 1), np.array([(-r_, 0, 0), (0, 0, r_), (r_, 0, 0), (0, 0, -r_)]), rgb('#2f4a40') * g.uniform(.75, 1.2, len(q))[:, None])
    for L, yw, o in ((W, 0, D / 2), (D, 90, W / 2), (W, 180, D / 2), (D, -90, W / 2)):          # round the edge: a dark line, and long tiles between that and the wall, mitred
        with m.at((0, 0, 0), yaw=yw):
            k = round((L - 2 * b) / .47); x = np.linspace(-L / 2 + b, L / 2 - b, k + 1)
            for i in range(k): lay(np.array([((x[i] + x[i + 1]) / 2, y - .0005, 0)]), np.array([(-(x[1] - x[0]) / 2 + j, 0, o - .06), ((x[1] - x[0]) / 2 - j, 0, o - .06), ((x[1] - x[0]) / 2 - j, 0, o - b + .062), (-(x[1] - x[0]) / 2 + j, 0, o - b + .062)]), (rgb('#b9ab8a') * g.uniform(.86, 1.08))[None])
            for a0, a1, c in ((b - .056, b - .004, '#2f4a40'),): m.quad((-L / 2 + a1, y - .001, o - a1), (-L / 2 + a0, y - .001, o - a0), (L / 2 - a0, y - .001, o - a0), (L / 2 - a1, y - .001, o - a1), c, STONE, (0, 1, 0), solid=False)
            m.quad((-L / 2 + .06, y - .0005, o - .06), (-L / 2 + b - .062, y - .0005, o - .06), (-L / 2 + b - .062, y - .0005, o - b + .062), (-L / 2 + .06, y - .0005, o - b + .062), '#7c3f30', STONE, (0, 1, 0), solid=False)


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
        m.quad((-W / 2, -.02, D / 2), (W / 2, -.02, D / 2), (W / 2, -.02, -D / 2), (-W / 2, -.02, -D / 2), WOODC, WOOD, (0, 1, 0), solid=False)
        m.col.append(m.point(np.array([[(-W / 2, 0, D / 2), (W / 2, 0, D / 2), (W / 2, 0, -D / 2)], [(-W / 2, 0, D / 2), (W / 2, 0, -D / 2), (-W / 2, 0, -D / 2)]])))          # what lies on the boards lies on top of them
        # what holds it up: piles on stone pads, bearers, joists, and braces where it stands over water
        rp = np.random.default_rng(77); xs_, zs_ = (-3.85, -1.3, 1.3, 3.85), (-3.35, -1.1, 1.15, 3.35); g = lambda x, z: float(height(x, z + z0)) - 1.15
        for z in zs_:
            pr.beam(m, (-4.0, -.30, z), (4.0, -.30, z), .16, .20, WOODD, rp)
            for x in xs_:
                y = g(x, z); pr.turned(m, [], WOODD) if False else None
                if y > -.5: m.box((.62, 1.0, .62), pr.tint(STN, rp), STONE, .05, pos=(x, min(-.42, y) - .48 + .06, z)); continue
                zi = z - .07 * (z == zs_[0]); pr.log(m, (x, y - .5, zi), (x, -.38, zi), .140, .118, rp, bend=.02, cap=False); m.box((.55, .22, .55), pr.tint(STN2, rp), STONE, .05, pos=(x, y + .02, z), solid=False)
                if x > 0 and y < -1.2: pr.beam(m, (x, y + .4, z + .13), (x - 2.4 if x > 3 else -1.3, -.45, z + .13), .07, .12, WOODD, rp)
        for x in np.linspace(-3.9, 3.9, 14): pr.beam(m, (x, -.14, -3.45), (x, -.14, 3.45), .08, .13, WOODD, rp)
        for i in range(11):                                  # a dry stone footing where the bank meets the back wall
            low = min(g(-3.75 + i * .75 + t, z) for t in (-.4, 0, .4) for z in (-3.65, -3.2))
            for k in range(int(np.ceil((-.06 - low) / .27)) + 1): m.box((.74, .27, .42), pr.tint(STN, rp, .75, 1.1), STONE, .05, pos=(-3.75 + i * .75 + (k % 2) * .2 - .1, -.20 - k * .27, -3.42), solid=False)
        def planks(L, h, holes, color):
            n = round(L / .22)
            for i in range(n):
                x = (i + .5) * L / n; cuts = sorted([(o[1], o[3]) for o in holes if o[0] < x < o[2]]); y = 0
                for a, b in cuts + [(h, h)]:
                    e = .03 * ((i == 0) - (i == n - 1))          # the last ones end inside the other wall, out of the daylight
                    if a - y > .05: m.box((L / n - abs(e), a - y, .06), np.asarray(rgb(color)) * rng.uniform(.82, 1.12), WOOD, .012, pos=(x + e / 2, (a + y) / 2, -.03), solid=True)
                    y = b
        side = [(1.3125, .95, 2.844, 2.25), (4.156, .95, 5.6875, 2.25)]          # between one board and another
        for yw, off, L, holes in ((180, D / 2, W, []), (90, W / 2, D, side), (-90, W / 2, D, side)):
            with m.at((0, 0, 0), yaw=yw):
                with m.at((-L / 2, 0, off)):
                    planks(L, H, holes, '#4f8a94')
                    for o in holes:
                        for a, b, c, d in ((o[0] - .055, o[1], .13, o[3] - o[1]), (o[2] + .055, o[1], .13, o[3] - o[1])): m.box((c, d + .2, .14), CHALK, WOOD, .015, pos=(a, b + d / 2, -.02), solid=False)
                        for y in (o[1] - .05, o[3] + .05): m.box((o[2] - o[0] + .3, .12, .16), CHALK, WOOD, .015, pos=((o[0] + o[2]) / 2, y, 0), solid=False)
                        MARKS.setdefault('glazed', []).append([list(map(float, m.point(p))) for p in ((o[0], o[1], -.03), (o[2], o[1], -.03), (o[2], o[3], -.03), (o[0], o[3], -.03))])
                        m.box((.05, o[3] - o[1], .05), CHALK, WOOD, .01, pos=((o[0] + o[2]) / 2, (o[1] + o[3]) / 2, -.03), solid=False); m.box((o[2] - o[0], .05, .044), CHALK, WOOD, .01, pos=((o[0] + o[2]) / 2, (o[1] + o[3]) / 2, -.03), solid=False)
        for sx in (-1, 1):
            for sz in (-1, 1):                               # the post is outside; what shows in the room is a piece of its own, or daylight runs along it into the corner
                m.box((.2, H + .1, .2), CHALK, WOOD, .02, pos=(sx * (W / 2 + .05), H / 2, sz * (D / 2 + .05)))
                m.box((.07, H, .07), CHALK if sz > 0 else WOODC, WOOD, .012, pos=(sx * (W / 2 - .085), H / 2, sz * (D / 2 - .085)), solid=False, fine=True)
        m.box((W, .26, .2), CHALK, WOOD, pos=(0, H, D / 2)); m.box((W, .2, .2), CHALK, WOOD, pos=(0, H, -D / 2))
        rise = 2.0
        for sx in (-1, 1):
            a, b, c, e = (sx * (W / 2 + .55), H - .22, D / 2 + .8), (sx * (W / 2 + .55), H - .22, -D / 2 - .4), (0, H + rise, -D / 2 - .4), (0, H + rise, D / 2 + .8)
            if sx < 0: a, b, c, e = b, a, e, c
            m.tiles(a, b, c, e, TERRA, rng, .3, .42); m.quad(*(np.array(q) - (0, .07, 0) for q in (a, b, c, e)), WOODD, WOOD); boards(m, *(np.array(q) - (0, .10, 0) for q in (b, a, e, c)), 9, rng)
            for z in (D / 2 + .79, -D / 2 - .39): pr.beam(m, (sx * (W / 2 + .57), H - .34, z), (0, H + rise - .10, z), .05, .23, CHALK, rng)
            for z in np.arange(-D / 2 - .2, D / 2 + .7, .72): pr.beam(m, (sx * (W / 2 + .5), H - .33, z), (sx * .04, H + rise - .17, z), .07, .11, WOODD, rng)
        m.barrels((0, H + rise + .03, D / 2 + .85), (0, H + rise + .03, -D / 2 - .45), np.array((1., 0, 0)), np.array((0, 1., 0)), TERRA, np.random.default_rng(61), .165, .42, (-14, 194)); pr.beam(m, (0, H + rise - .19, D / 2 + .7), (0, H + rise - .19, -D / 2 - .3), .05, .17, WOODD, rng)
        for z in (D / 2, -D / 2):
            m.tris([[(-W / 2, H, z), (W / 2, H, z), (0, H + rise - .1, z)]], [[(0, 0, 1)] * 3], '#4f8a94', WOOD); m.tris([[(W / 2, H, z - .06), (-W / 2, H, z - .06), (0, H + rise - .1, z - .06)]], [[(0, 0, -1)] * 3], '#4f8a94' if z < 0 else WOODC, WOOD)
        for z in np.linspace(-D / 2 + .5, D / 2 - .1, 5):       # trusses: tie beam, king post in an iron strap, two struts
            m.box((W - .02, .17, .15), WOODD, WOOD, .014, pos=(0, H, z), solid=False, fine=True); m.box((.13, rise - .16, .13), WOODD, WOOD, .012, pos=(0, H + rise / 2 - .02, z), solid=False, fine=True); m.box((.145, .16, .165), pr.IRONB, METAL, .006, pos=(0, H + .10, z), solid=False, fine=True)
            for s in (-1, 1):
                pr.beam(m, (s * .05, H + .22, z), (s * 1.75, H + .96, z), .09, .09, WOODD, rng); pr.beam(m, (s * (W / 2 - .02), H - .02, z), (s * .05, H + rise - .26, z), .12, .16, WOODD, rng)       # what the struts hold up
        # the long shelf where things people asked for wait, and the bench
        with m.at((1.9, 0, -D / 2 + .06)): pr.wall_shelf(m, rng)
        MARKS['shelf'] = [[*map(float, m.point((.6 + i * .65, .966, -D / 2 + .26)))] for i in range(5)]
        with m.at((W / 2 - .5, 0, .3), yaw=-90):
            pr.workbench(m, rng); mark(m, 'rooms', 'bench', (0, .95, 0))
        m.box((1.15, .012, 1.30), pr.IRONB, METAL, .003, pos=(-W / 2 + .66, .006, -2.62), solid=False)
        with m.at((-W / 2 + 1.32, .012, -3.12)): pr.bucket(m, rng)
        with m.at((-W / 2 + .7, .012, -2.62), yaw=90): furniture(m, 'stove', rng, back=.70, wall=.06)
        iron = lambda: pr.tint(pr.IRONB, rp, .85, 1.1)
        UP_ = 1.05                                            # clear of the ridge, or it wouldn't draw
        with m.at((-W / 2, 2.142, -2.92)):                    # the flue outside: a plate, a tee with a soot cap, a stack stood clear of the eave
            m.box((.022, .34, .34), iron(), METAL, .004, pos=(-.030, 0, 0), solid=False, fine=True); [m.ball(.012, pr.IRONL, METAL, (-.042, y, z), .7, 7, 4, solid=False) for y in (-.14, .14) for z in (-.14, .14)]
            m.tube([(-.10, 0, 0), (-.88, 0, 0)], .0725, iron(), METAL, 14, solid=False); m.tube([(-.72, 0, 0), (-.76, 0, 0)], .078, pr.IRONL, METAL, 14, solid=False)
            with m.at((-.88, 0, 0)):
                m.lathe([(0, -.200), (.082, -.200), (.082, -.150), (.074, -.150), (.074, .12), (.080, .125), (.080, .150), (.073, .155), (.073, .66), (.079, .665), (.079, .70), (.072, .705), (.072, 1.16), (.078, 1.165), (.078, 1.20), (.072, 1.205), (.072, 1.42 + UP_), (.062, 1.42 + UP_), (.062, 1.30 + UP_), (0, UP_ + 1.30)], iron(), METAL, 18, solid=False, crease=30)
                for k in range(4): q = (k + .5) * math.pi / 2; m.tube([(.071 * math.cos(q), 1.36 + UP_, .071 * math.sin(q)), (.095 * math.cos(q), 1.50 + UP_, .095 * math.sin(q))], .007, pr.IRONL, METAL, 6, solid=False)
                m.lathe([(q, y + UP_) for q, y in ((0, 1.485), (.155, 1.485), (.160, 1.497), (.012, 1.600), (.010, 1.62), (0, 1.625))], iron(), METAL, 20, solid=False)
                for y in (.40, .585, 1.80): m.lathe([(.075, y), (.081, y), (.081, y + .03), (.075, y + .03)], pr.IRONL, METAL, 16, solid=False)
            for sg in (-1, 1): e_ = .75; m.tube([(e_, H - .20 + rise * (e_ + .55) / (W / 2 + .55) - 2.142, sg * .62), (-.80, 1.815, sg * .076), (-.90, 1.815, sg * .076)], .0095, pr.IRONB, METAL, 6, solid=False)          # held to the roof, up where the wind has it
            for y in (.415, ): [m.tube([(-.02, y - .02, sg * .20), (-.80, y, sg * .076), (-.90, y, sg * .076)], .0095, pr.IRONB, METAL, 6, solid=False) for sg in (-1, 1)]; [m.box((.014, .10, .05), pr.IRONB, METAL, .003, pos=(-.020, y - .02, sg * .20), solid=False, fine=True) for sg in (-1, 1)]
        with m.at((-W / 2 + .75, 0, .4), yaw=0): furniture(m, 'bed', rng)
        with m.at((-W / 2 + .5, 0, 2.6)): furniture(m, 'barrel', rng)
        with m.at((-.92, 1.36, -D / 2 + .06)):            # letter board, first thing you see: low enough to reach from a chair
            m.box((1.5, 1.0, .05), '#b48c5e', CLOTH, .01)
            k = 5200; c = np.column_stack([rng.uniform(-.735, .735, k), rng.uniform(-.485, .485, k), .0256 + np.arange(k) * 1e-7]); a = rng.uniform(0, 2 * math.pi, k)          # cork
            q = [c + np.column_stack([np.cos(a + b), np.sin(a + b), a * 0]) * rng.uniform(.0014, .0046, (k, 1)) for b in (0, 1.7, 3.0, 4.6)]
            m.tris(np.concatenate([np.stack([q[0], q[1], q[2]], 1), np.stack([q[0], q[2], q[3]], 1)]), np.tile((0., 0., 1.), (2 * k, 3, 1)), np.tile((rgb('#b48c5e') * rng.choice([.55, .74, .86, 1.10, 1.22], (k, 1), p=[.08, .24, .30, .23, .15]))[:, None], (2, 3, 1)), CLOTH, solid=False)
            with m.at((0, 0, -.005)): pr.frame(m, 1.5, 1.0, WOODC, .06, .055)
            mark(m, 'rooms', 'letters', (0, 0, .04))
            for i in range(6):                                # a pin for each letter; it stays when the letter goes
                x, y = (i % 3 - 1) * .40, .22 - i // 3 * .40 + .080; zp = (.0385, .0395, .0350, .0308, .0380, .0400)[i]; m.tube([(x, y, .02), (x, y, zp + .006)], .0011, pr.IRONL, METAL, 5, solid=False)
                with m.at((x, y, zp), pitch=90): m.lathe([(0, 0), (.006, .001), (.0085, .005), (.006, .009), (0, .011)], [MUST, '#a8433a', '#3f6f86'][i % 3], METAL, 22, solid=False)
        # somebody lives here
        with m.at((.35, .001, -.7)): pr.rug(m, rng)
        with m.at((2.75, 0, -.1), yaw=78): furniture(m, 'chair', rng)
        with m.at((W / 2 - .5, .945, .3), yaw=-90):         # the bench: a lamp's reach of mess
            for j, (x, z, a, h) in enumerate(((-.5, .05, 8, .25), (-.47, .06, -5, .235))):          # a third on top, and a mug, are yours to pick up
                with m.at((x, .001 + j * .037, z), yaw=a): pr.bookflat(m, rng, h, .036, .17)
            m.box((.23, .073, .155), WOODL, WOOD, 0, pos=(-.485, .0375, .055)); pr.drop(m)          # solid, for the one on top
            with m.at((.55, .003, .05), yaw=20):              # a chart, held flat by a rule
                m.grid(lambda u, v: np.stack([(u - .5) * .5, .002 + .018 * np.maximum(0, np.abs(u - .5) * 2 - .8) * 5 * (v + .4), (.5 - v) * .36], -1), 14, 4, '#e2d3ad', PLAIN, solid=False)
                for k in range(4): m.tube([((t - .5) * .4, .0045, .05 * math.sin(t * 6 + k) - .09 + k * .055) for t in np.linspace(0, 1, 14)], .0011, '#5f86a0', PLAIN, 3, solid=False)
                with m.at((.05, .008, 0), yaw=70): m.box((.30, .005, .03), WOODL, WOOD, 0, solid=False)
        for y, n in ((1.464, 1), (1.964, 1)):                    # what's on the other shelves
            x = .22
            while x < 3.45:
                k = int(rng.integers(0, 5))
                with m.at((x, y, -D / 2 + .25)):
                    if k < 2:
                        q = 0
                        for j in range(int(rng.integers(3, 7))):
                            t = rng.uniform(.018, .04)
                            with m.at((q, 0, .03)): pr.book(m, rng, rng.uniform(.18, .27), t)
                            q += t + .001
                        x += q
                    elif k == 2:
                        with m.at((.08, 0, 0)): pr.tin(m, rng)
                        x += .14
                    elif k == 3:
                        for j in range(2):
                            with m.at((.06 + j * .14, 0, rng.uniform(-.03, .03))): pr.jar(m, rng, 1.05)
                        x += .25
                    else:
                        with m.at((.13, .001, 0)): pr.ropecoil(m, .115, 4, .012, rng)
                        x += .24
                if 1.75 < x < 1.95: x = 1.97
                x += rng.uniform(.03, .18)
        for i, (x, c, L) in enumerate(((-2.46, '#3f6f86', .98), (-1.96, MUST, .86))):     # coats on pegs by the bed
            with m.at((x, 1.74, -D / 2 + .16)): pr.coat(m, rng, c, L)
        m.box((1.2, .09, .02), WOODC, WOOD, .006, pos=(-2.21, 1.74, -D / 2 + .065), solid=False, fine=True)
        for p in ((-1.2, 2.55, float(np.linspace(-D / 2 + .5, D / 2 - .1, 5)[2])), (1.8, 2.55, float(np.linspace(-D / 2 + .5, D / 2 - .1, 5)[3]))):
            with m.at(p): pr.hanging_lamp(m, H - .085 - p[1])
            MARKS['lamps'].append([*map(float, m.point((p[0], p[1] - .215, p[2])))])        # below the oil, or the oil hides it
        # life preserver, oars, coil, net floats
        with m.at((-W / 2 + .10, 1.75, 2.85), yaw=90): pr.life_ring(m, rng); m.tube([(0, .236, -.09), (0, .249, .095)], .013, WOODC, WOOD, 9, solid=False); m.ball(.0135, WOODC, WOOD, (0, .249, .095), .6, 9, 5, solid=False)
        # a skiff hung up for the winter, wood for the stove, what's waiting to be mended
        r2 = np.random.default_rng(202); sx, sz, keel = -2.45, 1.80, 2.92
        with m.at((sx, keel - .52, sz), yaw=180), m.tag('skiff'): places.upturned(m, r2, 3.6, 1.10, .45, '#d0a94e', hull)
        for z_, b in ((.2, .40), (3.4, .36)): m.tube(pr.curve([(sx - .10, H + .10, z_), (sx - .16, H - .05, z_ + .01), (sx - b, keel - .18, z_ + (.05 if z_ < 1 else -.05)), (sx - b - .01, keel - .54, z_ + (.09 if z_ < 1 else -.09)), (sx, keel - .60, z_ + (.10 if z_ < 1 else -.10)), (sx + b + .01, keel - .54, z_ + (.09 if z_ < 1 else -.09)), (sx + b, keel - .18, z_ + (.05 if z_ < 1 else -.05)), (sx + .16, H - .05, z_ + .01), (sx + .10, H + .10, z_), (sx, H + .105, z_), (sx - .10, H + .10, z_)], 6), .012, pr.ROPE, LAID, 7, solid=False)
        with m.at((-.92, .001, -D / 2 + .25)): places.woodpile(m, r2)
        with m.at((3.02, .001, -D / 2 + .42), yaw=4): furniture(m, 'crate', r2, lid=True, s=.56)
        with m.at((2.36, .001, -D / 2 + .38), yaw=-7): furniture(m, 'crate', r2, lid=False)
        with m.at((1.72, .001, -D / 2 + .30)): pr.carboy(m, r2)
        for x, yw, tip in ((3.52, 187, 0), (3.66, 176, 0)):
            with m.at((x, .001, 2.42), yaw=yw - 90): pr.boot(m, '#33453d', 1.0, tip)
        with m.at((3.45, .001, 2.95)): pr.ropecoil(m, .21, 6, .014, r2)
        with m.at((2.90, .001, 3.12)): pr.basket(m, r2, .22, .18)
        for i in range(2):
            with m.at((-W / 2 + .34 + i * .16, 0, 3.30), roll=5.5 - i, pitch=2): pr.oar(m, rng, c=[CHALK, BLUE][i])
        for sx, zs in ((1, (-1.45, 1.45)), (-1, (-1.45, 1.45))): pass
    # and a way ashore: a walk of boards from the jetty along the side of the house, to where the bank is as high as the floor
    rj = np.random.default_rng(909); wx, wy, end = 4.80, 1.10, -99.55
    def board(x, z, yaw, L): 
        with m.at((x, wy + rj.normal(0, .003), z), yaw=yaw + rj.normal(0, .5)):
            m.box((L + rj.uniform(-.05, .05), .06, rj.uniform(.262, .284)), pr.tint(('#a18a6e', '#948069', '#ab9474')[int(rj.integers(3))], rj, .84, 1.1), DEAD, .012, solid=True, fine=True)
            for sx in (-1, 1):
                for q in (-.07, .07): pr.nail(m, (sx * (L / 2 - .15) + rj.normal(0, .012), .030, q + rj.normal(0, .008)), 1, 1, .008)
    for i in range(14): board(1.50 + i * .2925, -87.78, 90, 1.02)
    for i in range(38): board(wx, -88.47 - i * .2925, 0, 1.08)
    for z in (-88.14, -87.42): pr.beam(m, (1.30, wy - .115, z), (5.36, wy - .115, z), .09, .17, '#7d6b56', rj, .010, .03, DEAD)
    for x in (wx - .40, wx + .40): pr.beam(m, (x, wy - .115, -88.2), (x, wy - .115, end + .02), .09, .17, '#7d6b56', rj, .010, .03, DEAD)
    tops = []
    for z in (-87.78, -90.2, -92.6, -95.0, -97.3):
        for x in (wx - .47, wx + .62):
            tall = x > wx; y = float(height(x, z)); pr.log(m, (x, y - .5, z), (x, 2.06 if tall else wy - .20, z), .098, .080, rj, bend=.01, cap=tall)
            if tall: tops.append((x, 1.98, z))
        pr.beam(m, (wx - .62, wy - .255, z - .11), (wx + .74, wy - .255, z - .11), .09, .15, '#75634f', rj, .012, 0, DEAD)
    for k, (a, b) in enumerate(zip(tops, tops[1:])): e = .11 + .006 * (k % 2); pr.beam(m, (a[0] - e, a[1] + .004 * (k % 2), a[2] + .10), (b[0] - e, b[1] + .004 * (k % 2), b[2] - .10), .06, .10, '#8f7b63', rj, .010, .004, DEAD)          # something to hold on to in the dark
    # jetty
    m2 = 0
    for i in range(74):
        z = z0 + 3.5 + .15 + i * .3
        if z > -66: break
        rj = np.random.default_rng(900 + i); dy = 1.1 - smooth(-86, -80, z) * .45; nz, w_ = rng.normal(0, .008), rng.uniform(-.06, .06)
        with m.at((rj.normal(0, .015), dy + nz * .5, z), yaw=rj.normal(0, .5), roll=rj.normal(0, .12), pitch=-math.degrees(math.atan2(float(smooth(-86, -80, z + .1) - smooth(-86, -80, z - .1)) * .45, .2)) * -1):
            m.box((2.6 + w_, .06, rj.uniform(.262, .284)), pr.tint(('#a18a6e', '#948069', '#ab9474')[i % 3], rj, .84, 1.1), DEAD, .012, solid=True, fine=True)
            for sx in (-1, 1):
                for q in (-.07, .07): pr.nail(m, (sx * (1.14 + rj.normal(0, .012)), .030, q + rj.normal(0, .008)), 1, 1, .008)
    rj = np.random.default_rng(899); deck = lambda z: 1.1 - float(smooth(-86, -80, z)) * .45 - .03; cuts = [z0 + 3.45, *np.arange(-87, -66, 3.3), -65.95]
    for a_, b_ in zip(cuts, cuts[1:]):                       # stringers under the boards, scarfed over a bearer at each pair of posts
        for sx in (-1, 1):
            ks = np.linspace(a_ - .10, b_ + .10, 5 if a_ < -79 else 2)
            for k, (c_, d_) in enumerate(zip(ks, ks[1:])): e = 1.14 + .006 * (k % 2); pr.beam(m, (sx * e, deck(c_) - .085, c_), (sx * e, deck(d_) - .085, d_), .09, .17, '#7d6b56', rj, .010, .03, DEAD)
    for z in np.arange(-87, -65, 3.3):
        for sx in (-1, 1):
            y = float(height(sx * 1.2, z)); t = 1.75 if (round(z * 10) // 33) % 2 else 1.0
            with m.at((sx * 1.36, 0, z)): pr.jetty_post(m, rng, y - .4, t, t > 1.5 and rng.random() < .5 or sx < 0 and abs(z + 67.2) < .1); MARKS.setdefault('perches', []).append([*map(float, m.point((.02 * math.sin(t * 2), t, .02 * math.cos(t * 2.4))))])
        pr.beam(m, (-1.62, deck(z) - .255, z - .13), (1.62, deck(z) - .255, z - .13), .10, .17, '#75634f', rj, .012, 0, DEAD)          # a bearer, bolted to both
        for sx in (-1, 1): pr.nail(m, (sx * 1.36, deck(z) - .255, z - .181), 2, -1, .022)
    with m.at((-1.36, .75, -66.2)):
        pr.yard_lamp(m, rng, down=.75 - float(lies(-1.36, -66.2)) + .5)
        with m.at((.50, 2.51, 0)): MARKS['lamps'].append([*map(float, m.point((0, .0, 0)))])
    weeds(m, [(x, float(lies(x, z)) - .02, z) for x in np.arange(-6, 6.1, .45) for z in np.arange(-92, -78, .5) if -1.9 < lies(x, z) < -.12], rng, 220, (.3, .8), .026, '#8a8c48', on=lambda p: lies(p[0], p[2], False))
    return m


CHUNKS = dict(ground=ground, civic=civic, walls=walls, props=street, shore=shore, meadow=meadow, boathouse=boathouse,
              **{f'h_{k}': (lambda k=k: houses(k)) for k in ('upper', 'middle', 'square', 'lower', 'west', 'quay')})


def plainer(P, N, err):
    """The same shape in fewer triangles, nowhere more than err metres off. Returns corners of the old ones."""
    from thin import fewer
    p, n = P.reshape(-1, 3), N.reshape(-1, 3); _, first, i = np.unique(np.round(np.c_[p * 2e4, n * 6]), axis=0, return_index=True, return_inverse=True); i = i.reshape(-1).astype(np.uint32)
    return first[fewer(i, np.ascontiguousarray(p[first], np.float32), np.ascontiguousarray(n[first], np.float32), np.full(3, .004), err).astype(int)]


STOUT = dict(lamp=.005, barrel=.02, well=.02, crate=.008, trestle=.02, sign=.02, dial=.003, wash_pole=.02, crane=.02, cart=.03, stall=.03, bench=.03, treebench=.03)          # and how plain it may get there, in metres

def lite(built):
    """The town twice more, without weed or trim: `lite` shows in the pools, `cast` is shape alone and stops the sun."""
    small = Mesh()          # what stands about in rooms and streets and is too small to be worth a shadow from afar: drawn only when you are near
    for part, names in dict(square=('civic', 'h_square', 'h_middle', 'props', 'walls'), low=('h_lower', 'h_quay', 'h_upper', 'h_west', 'boathouse')).items():
        m, c = Mesh(), Mesh()
        for n, src, _ in built:
            if n not in names: continue
            all_ = P, N, C, K, S, G = src.soup()
            a = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2
            # every face of a small thing goes together, so nothing is left with holes
            piece = np.repeat(np.arange(len(src.P)), [len(p) for p in src.P])
            size = np.bincount(piece, a)[piece]
            stout = np.zeros(len(src.P), bool)
            tiny = np.full(len(src.P), .012)
            for t, i, e in src.tags: stout[i:e] |= t in STOUT; tiny[i:e] = .06 if STOUT.get(t, 0) > .025 else tiny[i:e]          # what stands in a pool is small, and still has to be in it
            within = np.zeros(len(src.P), int)
            for t, i, e in src.tags: within[i:e] += t not in ('bakery', 'school', 'mill')
            lift_ = np.zeros(len(P)); mid = P.mean(1); room = np.any([(np.abs(mid[:, 0] - x) < u - .9) & (np.abs(mid[:, 2] - z) < v - .9) for x, z, u, v in HALLS[:5]], 0) & (n[:2] == 'h_') & (within[piece] > 1)          # nobody sees the chairs from a pool in the street
            pane = (K == WEED) & (n == 'civic') & (np.abs(S).max(1) == 0)          # stained glass, thin as a leaf and painted as one
            least = np.where(room, 1e9, np.where(pane | (K == PLASTER), .012, np.where(np.isin(K, (STONE, ASHLAR, PAINT, GLASS)) & (n != 'boathouse'), .09, .45))); k = ((K != WEED) | pane) & (K != TILE) & ((size > least) | stout[piece] & (size > tiny[piece])) & (~stout[piece] | (a > 4e-5)) & ~np.isin(piece, list(getattr(src, 'unmirrored', ())))
            for i, c_ in getattr(src, 'sheath', {}).items(): K[piece == i] = TILE; C[piece == i] = c_          # the roofs, as they look from above
            for i, o_ in getattr(src, 'proud', {}).items(): j_ = piece == i; lift_[j_] = o_
            # never a face alone: that leaves a slit. And a wall is one, though it was built in strips between its windows: each made plainer by itself, they part
            of = np.arange(len(src.P)); tint_ = np.round(np.array([c_[0, 0] if len(c_) else (0, 0, 0) for c_ in src.C]) * 40).astype(int); inn = np.zeros(len(src.P), int)
            for h_, (t, i, e) in enumerate(src.tags): inn[i:e] = np.where((inn[i:e] == 0) & t.startswith('house'), h_ + 1, inn[i:e])
            wall = np.array([bool(len(k_)) and k_[0] == PLASTER for k_ in src.K]); _, g_ = np.unique(np.c_[inn, tint_], axis=0, return_inverse=True); of = np.where(wall, len(src.P) + g_.reshape(-1), of)
            q = np.flatnonzero(k & ~stout[piece]); q = q[np.argsort(of[piece[q]], kind='stable')]; q = np.concatenate([(j[:, None] * 3 + np.arange(3)).reshape(-1) if len(j) < 12 else (lambda c_: j[c_ // 3] * 3 + c_ % 3)(plainer(P[j], N[j], .015)) for j in np.split(q, np.flatnonzero(np.diff(of[piece[q]])) + 1)])
            m.K.append(K[q[::3] // 3])
            for l, x in (('P', P + N * lift_[:, None, None]), ('N', N), ('C', C), ('S', S), ('G', G)): getattr(m, l).append(x[q // 3, q % 3].reshape(-1, *x.shape[1:]))
            for i, e, fine in ((i, e, STOUT[t]) for t, i, e in src.tags if t in STOUT):          # those in few faces: a pool shows no more
                q = np.flatnonzero(k & (piece >= i) & (piece < e) & stout[piece])
                if len(q) == 0: continue
                c_ = plainer(P[q], N[q], fine); w = (q[c_ // 3], c_ % 3); m.K.append(K[w[0][::3]])
                for l, x in (('P', P), ('N', N), ('C', C), ('S', S), ('G', G)): getattr(m, l).append(x[w].reshape(-1, *x.shape[1:]))
            # for the sun, what is made of many small faces is drawn with fewer: only leave some out and light gets in
            ends = np.cumsum([0] + [len(p) for p in src.P]); keep, few = [], []
            no = getattr(src, 'shadeless', ()); thin = {j for t, i, e in src.tags if t in ('chair', 'lamp') and n == 'props' for j in range(i, e) if t != 'lamp' or a[ends[j]:ends[j + 1]].sum() > .004}          # these stand in the sun; and a lamp's hood stands on its sooty glass
            for j, (i, e) in enumerate(zip(ends, ends[1:])):
                if j and K[i:e].size and e - i == i - ends[j - 1] and K[i] == CLOTH and np.allclose(mid[i:e].mean(0), mid[ends[j - 1]:i].mean(0), atol=1e-4): continue          # the other side of the same cloth: with both, its edge is no edge, and it gets eaten away
                if j not in thin and (j in no and (K[i] != PLASTER or a[i:e].sum() < .5) or K[i] == WEED or K[i] == TILE and e - i > 1500 or a[i:e].sum() < (.07 if K[i] in (PAINT, PLASTER) else .05 if K[i] == STONE and n == 'civic' else .45 if n[0] == 'h' or n == 'civic' else .16)):
                    if e > i and j not in no and a[i:e].sum() > (.010 if n[0] in 'hb' else .03) and K[i] not in (WEED, TILE, PLASTER) and (n in ('boathouse', 'props', 'walls', 'civic') or n[0] == 'h' and any(abs(mid[i:e, 0].mean() - x) < u - .3 and abs(mid[i:e, 2].mean() - z) < v - .3 for x, z, u, v in HALLS[:6])): few.append(np.arange(i * 3, e * 3) if e - i < 60 else i * 3 + plainer(P[i:e], N[i:e], .012))
                    continue          # slats shut out the sun together
                keep.append(np.arange(i * 3, e * 3) if e - i < 60 else i * 3 + plainer(P[i:e], N[i:e], .03 if K[i] == TILE else .012))
            back = np.array([.88, -.10, -.39]) * (.13 if n[0] == 'h' or n in ('civic', 'walls') else 0)          # a hand behind its own walls, straight along the light: no shadow moves, and no wall is in its own. Not a door or a chair, thinner than that: the sun would get in between them and their shadows
            fro = np.array([.88, -.10, -.39]) * .025 * ~np.isin(K, (PLASTER, STONE, ASHLAR, LAID))[:, None, None]          # and a finger's breadth for the rest, or a low sun speckles every edge with its own shadow
            if few:
                k = np.concatenate(few); small.K.append(K[k[::3] // 3])
                for l, x in (('P', P + fro), ('N', N), ('C', C), ('S', S), ('G', G)): getattr(small, l).append(x[k // 3, k % 3].reshape(-1, *x.shape[1:]))
            k = np.concatenate(keep)
            for l, x in (('P', P + fro + back * (np.isin(K, (PLASTER, STONE, ASHLAR, LAID)) * (N.mean(1) @ (-.88, .10, .39) > 0) * np.where(np.isin(piece, list(no)), 2.2, 1))[:, None, None]), ('N', N), ('C', C), ('S', S), ('G', G)): getattr(c, l).append(x[k // 3, k % 3].reshape(-1, *x.shape[1:]))
            c.K.append(K[k[::3] // 3])
            for i, q in src.proxy:
                own_ = stout[min(i, len(stout) - 1)]          # what is drawn board by board needs no stand-in in a pool, least of all a solid block
                for l, x in zip('PNCKSG', q): getattr(c, l).append(x); own_ or getattr(m, l).append(x)
        yield 'lite_' + part, m
        yield 'cast_' + part, c
    yield 'cast_rooms~0', small
    c = Mesh()                                                # and the trees, field walls and boulders, as far off as the sun's shadows reach
    for n, src, _ in built:
        if n not in ('shore', 'ground'): continue
        for t, i, e in src.tags:
            if t != 'shades': continue
            P, N, C, S, G = (np.concatenate(getattr(src, l)[i:e]) for l in 'PNCSG'); mid = P.mean((0, 1))
            if abs(mid[0]) > 100 or not -135 < mid[2] < 130: continue
            k = plainer(P, N, .24 if src.K[e - 1][0] == WEED else .05) if len(P) > 60 else np.arange(len(P) * 3); c.K.append(np.concatenate(src.K[i:e])[k[::3] // 3])
            for l, x in (('P', P), ('N', N), ('C', C), ('S', S), ('G', G)): getattr(c, l).append(x[k // 3, k % 3].reshape(-1, *x.shape[1:]))
    yield 'cast_land', c


PROBE = dict(lo=[-61., -28.5, -100.], n=[112, 24, 164], step=[1., 1.5, 1.])          # a metre apart: in an alley two metres wide, two apart would let the open street's light in

def probe(job):
    """Light at points in the air, for things that move."""
    k, glow = job; n, lo, st = PROBE['n'], np.array(PROBE['lo']), np.array(PROBE['step'])
    y, z, x = np.meshgrid(np.arange(k * n[1] // 4, (k + 1) * n[1] // 4), np.arange(n[2]), np.arange(n[0]), indexing='ij')
    p = (np.stack([x, y, z], -1).reshape(-1, 3) + .5) * st + lo
    sc = lit(load_glow(glow)); s, b, l = sc.bake(p, np.broadcast_to([0, 1.0, 0], p.shape).copy(), 64, 30)
    return np.stack([s, np.clip(b, 0, 1), np.clip(l, 0, 1), sc.bad], -1).reshape(-1, n[2], n[0], 4)


ROOM = (np.array([-60., -30., -98.]), np.array([48., 8., 62.]))

def load_glow(f): return Glow(ROOM[0], np.load(f, mmap_mode='r'))

ALL = None                       # everything that stops light. Made once, before the workers start, so they share it: it's most of the memory

def lit(glow=None): s = copy.copy(ALL); s.glow = glow; return s

def first(job):
    """Light on surfaces picked at random, and what each of them sees."""
    p, n, shape = job; return lit().bake(p, n, 20, cells=(ROOM[0], shape))

def glow(pool, P, N, f):
    lo, hi = ROOM; mid = P.mean(1); q = ((mid > lo) & (mid < hi)).all(1); T, M = P[q], N[q]; a = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1); rng = np.random.default_rng(1)
    i = rng.choice(len(T), 420000, p=a / a.sum()); u = np.sqrt(rng.random(len(i)))[:, None]; v = rng.random(len(i))[:, None]; p = T[i, 0] * (1 - u) + T[i, 1] * u * (1 - v) + T[i, 2] * u * v; n = norm(M[i].mean(1)); ok = ((p > lo) & (p < hi)).all(1); p, n = p[ok], n[ok]
    shape = (*np.ceil((hi - lo) / Glow.CELL).astype(int), 6, 3); r = pool.map(first, [(p[k::4], n[k::4], shape) for k in range(4)]); o = np.concatenate([np.arange(len(p))[k::4] for k in range(4)])
    s, b, l, land, alb = (np.concatenate(x) for x in zip(*r)); g = Glow.build(lo, hi, p[o], n[o], np.stack([s, b, l], 1), land, alb, 20); np.save(f, g.E)

def watch(pool):
    """A worker killed for want of memory takes its job with it, and the pool would wait for that job for ever."""
    import threading, time
    first_ = {w.pid for w in pool._pool}
    def look_in():
        while pool._state == 'RUN':
            if {w.pid for w in pool._pool} != first_: print('BUILD FAILED Error: a worker was killed, most likely for memory', flush=True); os._exit(1)
            time.sleep(2)
    threading.Thread(target=look_in, daemon=True).start()


def make(name):
    MARKS.clear(); MARKS.update(cupboards=[], finds={}, lamps=[], rooms={}, odds={}, lots=[])       # a worker builds several
    m = CHUNKS[name]()
    return name, slim(m), dict(MARKS)


def slim(m):                                               # half the memory, and to a hundredth of a millimetre the same
    for l in 'PNCSG': setattr(m, l, [np.asarray(q, np.float32) if getattr(q, 'dtype', None) == np.float64 else q for q in getattr(m, l)])
    return m


SMALL = [.05, .13, .35]          # across, in metres

HALLS = [(36.5, -3.6, 5, 5.4), (-20.6, -52, 5.4, 5), (-18.8, 31.2, 5.4, 4.5), (2.4, 31.2, 5.7, 4.5), (31, 43.4, 5, 5.4), (1.2, -17.6, 8.6, 5.4), (-9.6, -17.2, 3.4, 3.4)]        # places with an inside: x, z, half sizes

def walled(p, n, k): return (np.floor(k + .5) == PLASTER) & (np.abs(n[:, 1]) < .3) & np.any([(np.abs(p[:, 0] + n[:, 0] * .3 - x) < u - .3) & (np.abs(p[:, 2] + n[:, 2] * .3 - z) < v - .3) for x, z, u, v in HALLS], 0)          # painted walls you can stand between

MESH = {}                # what is to be baked: the workers see it where it lies, and nobody gets a copy

def bake(job):
    name, out = bake_(job); return name, {k: {l: a.astype(np.int32 if l == 'i' else np.float32) if isinstance(a, np.ndarray) else a for l, a in d.items()} for k, d in out.items()}


def bake_(job):
    name, rays, gl = job; m = MESH[name]; sc = lit(load_glow(gl))
    if name[:4] in ('lite', 'cast'):
        d = finish(m, sc, 6.0, 12)
        if name[:4] == 'lite':                                # so few corners, and most of them buried in the street or in the next wall: they take the light of the middles of their faces
            T = d['i']; c = d['p'][T].mean(1); n = norm(d['n'][T].mean(1)); a = np.linalg.norm(np.cross(d['p'][T[:, 1]] - d['p'][T[:, 0]], d['p'][T[:, 2]] - d['p'][T[:, 0]]), axis=1) + 1e-6; mid = sc.bake(c + n * np.where(np.floor(d['k'][T[:, 0]] + .5) == TILE, .20, .01)[:, None], n, 24)          # a roof's light is what falls on its tiles, not on the boards under them
            for k, g in zip(('sky', 'bounce'), mid): w = np.repeat(a, 3); d[k] = np.maximum(d[k], np.bincount(T.reshape(-1), np.repeat(g, 3) * w, len(d['p'])) / np.maximum(np.bincount(T.reshape(-1), w, len(d['p'])), 1e-9)).astype(np.float32)
        return name, {name: d}
    lim = (lambda q: np.where((q[..., 0] > 235) & (np.abs(q[..., 2] - 58) < 40) & (q[..., 1] > 6), 2.6, np.interp(np.linalg.norm(q[..., [0, 2]], axis=-1), [60, 90, 300], [1.5, 4, 40]))) if name in ('ground', 'shore', 'meadow') else .45 if name == 'boathouse' else (lambda q: np.where(np.any([(np.abs(q[..., 0] - x) < a) & (np.abs(q[..., 2] - z) < b) for x, z, a, b in HALLS], 0), .6, 1.5)) if name not in ('ground', 'shore', 'walls', 'props') else 1.5
    # small pieces go in meshes of their own, which game/world.gd stops drawing once they'd be a few pixels
    k = np.array([3 if q[0] in (WEED, GLOW) or name in ('ground', 'shore', 'meadow') else int(np.searchsorted(SMALL, np.linalg.norm(np.ptp(p.reshape(-1, 3), 0)))) for p, q in zip(m.P, m.K)]); out = {}
    for t_, a, b in m.tags:                                   # and so does furniture indoors: nobody sees that from two streets away
        if t_ == 'dial': k[a:b] = 3                           # but a clock is there to be read from the quay
        if name[:2] == 'h_' and not t_.startswith('house'):
            for i in range(a, b): c = (m.P[i].min((0, 1)) + m.P[i].max((0, 1))) / 2; k[i] = 4 if k[i] == 3 and any(abs(c[0] - x) < u - .5 and abs(c[2] - z) < v - .5 for x, z, u, v in HALLS) else k[i]
    for b in range(5):
        w = np.flatnonzero(k == b)
        if not len(w): continue
        if name == 'shore':                                   # too much to weld in one go: a few hundred thousand faces at a time, for the memory's sake
            parts, at_ = [], np.cumsum([len(m.P[i]) for i in w]) // 300000
            for g in np.unique(at_):
                t = Mesh()
                for l in 'PNCKSG': setattr(t, l, [getattr(m, l)[i] for i in w[at_ == g]])
                parts.append(finish(t, sc, lim, rays))
            up = np.cumsum([0] + [len(d['p']) for d in parts]); out[name] = {l: np.concatenate([d[l] + up[j] if l == 'i' else d[l] for j, d in enumerate(parts)]) for l in parts[0]}; continue
        t = Mesh()
        for l in 'PNCKSG': setattr(t, l, [getattr(m, l)[i] for i in w])
        out[name + ('' if b == 3 else f'~{b}')] = finish(t, sc, lim, 40 if name == 'boathouse' else rays, soft=(.16 if name == 'boathouse' else .10) if name not in ('ground', 'shore', 'meadow') else 0, calm=walled if b == 3 and (name[:2] == 'h_' or name == 'civic') else None, fill=name == 'ground')
    d = out[name]
    if m.col: d['col'] = np.concatenate(m.col).reshape(-1, 3)
    return name, out


if __name__ == '__main__':
    import time
    import ctypes
    import pickle
    t = time.time(); out = sys.argv[1]; rays = int(sys.argv[2]); same = sys.argv[3:] == ['light']; only = list(CHUNKS) if same else sys.argv[3:] or list(CHUNKS)    # name chunks to rebuild just those; 'light' bakes again what was built last
    os.makedirs('../build/cache', exist_ok=True); open('../build/cache/.gdignore', 'w').close()
    with Pool(4) as pool:
        watch(pool)
        fresh = [pickle.load(open(f'../build/cache/{n}.mesh', 'rb')) for n in CHUNKS] if same else pool.map(make, only, chunksize=1)
        if not same:
            from stands import settle, soup
            for b in fresh:
                if b[0] in ('props', 'boathouse', 'civic'): settle(b[0], b[1], soup((next((q for q in fresh if q[0] == 'ground'), None) or pickle.load(open('../build/cache/ground.mesh', 'rb')))[1]) if b[0] == 'props' else None)
        for b in fresh: pickle.dump(b, open(f'../build/cache/{b[0]}.mesh', 'wb'))
        load = lambda n: (b := pickle.load(open(f'../build/cache/{n}.mesh', 'rb')), slim(b[1]))[0]
        built = fresh + [load(n) for n in CHUNKS if n not in only]
        marks = {'finds': {}, 'rooms': {}, 'lamps': []}
        for _, _, k in built:
            for a, b in k.items():
                if isinstance(b, dict): marks.setdefault(a, {}).update(b)
                elif isinstance(b, list): marks[a] = marks.get(a, []) + [q for q in b if q not in marks.get(a, [])]
        print('built %.1fs' % (time.time() - t), {n: sum(map(len, m.P)) for n, m, _ in built})
        # weeds don't block light, nor cloth hung close to a wall, which would leave one bright point beside a dark one; everything else does
        block = [[i not in getattr(m, 'sheer', ()) and (k[0] != WEED or n in ('shore', 'meadow')) for i, k in enumerate(m.K)] for n, m, _ in built]
        occP = np.concatenate([np.concatenate([p for p, k in zip(m.P, b) if k]).astype('f4') for (n, m, _), b in zip(built, block)])
        occC = np.concatenate([np.concatenate([p for p, k in zip(m.C, b) if k]).astype('f4') for (n, m, _), b in zip(built, block)])
        occN = np.concatenate([np.concatenate([p for p, k in zip(m.N, b) if k]).astype('f4') for (n, m, _), b in zip(built, block)])
        fl = (np.cross(occP[:, 1] - occP[:, 0], occP[:, 2] - occP[:, 0]) * occN.sum(1)).sum(1) < 0; occP[fl] = occP[fl][:, ::-1]          # so a ray can tell the outside of a thing from the inside
        lamps = [(l, 4.4) for l in marks['lamps']]; gl = '../build/cache/glow.npy'
    todo = [(n, rays, gl) for n, m, _ in sorted(fresh, key=lambda b: -sum(map(len, b[1].P)))]; MESH.update({n: slim(m) for n, m, _ in fresh}); plain = list(lite(built)); MESH.update({n: slim(m) for n, m in plain}); todo += [(n, 12, gl) for n, _ in plain]; del built, fresh, block, fl, plain; gc.collect()
    ALL = Scene(occP, occC, lamps); del occC; ctypes.CDLL('libc.so.6').malloc_trim(0); ALL.s.run(np.zeros((1, 3), np.float32), np.array([[0, 1, 0]], np.float32))
    with Pool(int(os.environ.get('JOBS', 4))) as pool:
        watch(pool)
        if same or not sys.argv[3:] or not os.path.exists(gl): glow(pool, occP, occN, gl); print('glow %.1fs' % (time.time() - t))
        del occP, occN; res = dict(pool.imap_unordered(bake, todo, chunksize=1))
        if same or not sys.argv[3:]:                  # a stack of slices, buried points borrowing from their neighbours
            v = np.concatenate(pool.map(probe, [(k, gl) for k in range(4)])); bad, v = v[..., 3] > .5, v[..., :3]; best = np.zeros(bad.shape + (1,)); w = np.zeros_like(v)
            gz, gx = np.meshgrid(*(PROBE['lo'][i_] + (np.arange(PROBE['n'][i_]) + .5) * PROBE['step'][i_] for i_ in (2, 0)), indexing='ij'); hall = np.zeros(gz.shape)
            for i_, (x_, z_, u_, v_) in enumerate(HALLS): hall[(abs(gx - x_) < u_ - .8) & (abs(gz - z_) < v_ - .8)] = i_ + 1
            hall = np.broadcast_to(hall, bad.shape)
            for ax, s, k in ((0, -1, 8.), (0, 1, 1.), (1, -1, 1.), (1, 1, 1.), (2, -1, 1.), (2, 1, 1.)): g = k * (~np.roll(bad, s, ax) * np.where(np.roll(hall, s, ax) == hall, 1., 1e-4))[..., None]; w += g * np.roll(v, s, ax); best += g          # the one above, if that's in the air, and none from the far side of a wall
            v = np.where(bad[..., None], w / np.maximum(best, 1e-9), v)          # a dark room is not a buried one
            from PIL import Image
            Image.fromarray((np.clip(v, 0, 1).reshape(-1, v.shape[2], 3) ** .5 * 255).astype('uint8'), 'RGB').save('../build/probe.png')
        for n, d in res.items(): pickle.dump(d, open(f'../build/cache/{n}.bake', 'wb'))
        for n in CHUNKS:
            if n not in res: res[n] = pickle.load(open(f'../build/cache/{n}.bake', 'rb'))
        res = {k: d for r in res.values() for k, d in r.items()}
    marks['probe'] = PROBE
    write(out, res, marks)
    print('done %.1fs' % (time.time() - t), {n: (len(d['p']), len(d['i'])) for n, d in res.items()}, os.path.getsize(out) // 1000, 'kB')
