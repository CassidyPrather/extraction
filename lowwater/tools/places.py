"""What tells one corner of the town from another: a bus stop, somewhere to wash, whose boat goes where. Each stands on y = 0, or hangs on z = 0, and faces +z."""
import math
import numpy as np
from kit import *
import props as pr
from props import (own, tint, mix, wet, stroke, lettered, written, beam, plank, rod, turned, nail, loop, curve, silt, stood, rusty, onto, band, log, fbm, noise,
                   PINE, OAK, IRONB, IRONL, TAU)

INKED = '#4a4640'
CRAYON = dict(red='#b8443a', blue='#3f6fa0', green='#5d8a45', yellow='#d9a73a', brown='#7a5236', black='#3a3530', orange='#cf7a35', pink='#cf8a8a')


def say(c): return lambda V: np.ones(V.shape) * rgb(c)


# ---- on walls ----
def heights(m, rng):
    """Beside a door in a family's house: how tall, in pencil, every birthday. Up from the floor."""
    r = own(rng)
    for h, a in ((1.02, '4'), (1.092, '5'), (1.158, '6'), (1.214, '7'), (1.278, '8'), (1.330, '9')):
        e = r.normal(0, .003, 2); stroke(m, [(-.06 + e[0], h), (.045 + e[1], h + e[0])], .0040, .0022, INKED); written(m, a, .070, h - .016, .020, .0034, .0022, INKED)
    written(m, 'Tomas', -.085, 1.400, .030, .0042, .0022, INKED, run=.05)


def tallies(m, rng, groups, h=.13):
    """Sacks counted in charcoal: four and one across, and the last bunch not finished. groups: [(x, y, how many)]."""
    r = own(rng); c = '#38332d'
    for x, y, n in groups:
        for i in range(n):
            q = i // 5; k = i % 5; X = x + q * .185; e = r.normal(0, .004, 4)
            if k < 4: stroke(m, [(X + k * .030 + e[0], y + h + e[1]), (X + k * .030 + e[2], y + e[3])], .0085, .0022, c)
            else: stroke(m, [(X - .028 + e[0], y + h * .22 + e[1]), (X + .118 + e[2], y + h * .80 + e[3])], .0085, .0026, c)


def scrawl(m, x0, y0, x1, y1, n, c, w=.0062, z=.0022):          # colouring in
    for i in range(n): a, b = x0 + (x1 - x0) * i / n, x0 + (x1 - x0) * (i + .5) / n; e = (x1 - x0) / n; stroke(m, [(a, y0), (b, y1)], w, z, c); stroke(m, [(b, y1), (a + e, y0)], w, z, c)


def drawing(m, rng, what):
    """A child's picture, about 30 by 21, pinned up by its top corners."""
    r = own(rng); W, H, w, z = .30, .21, .0050, .0052; K = CRAYON; s = lambda pts, c, w=w, z=z: stroke(m, pts, w, z, K[c]); L = lambda pts, c, w=w: [s([a, b], c, w) for a, b in zip(pts, pts[1:])]
    ring = lambda x, y, q, c, sq=1.0, n=10: s([(x + q * math.cos(a), y + q * sq * math.sin(a)) for a in np.linspace(0, TAU * 1.03, n)], c)
    with m.at(roll=r.normal(0, 2.2)):
        curl = r.uniform(.006, .022); m.grid(lambda u, v: np.stack([(u - .5) * W, (v - .5) * H, .0018 + curl * np.clip((u - .72) / .28, 0, 1) ** 2 * np.clip((.45 - v) / .45, 0, 1)], -1), 8, 6, tint('#e4dcc4', r, .92, 1.04), PLAIN, True, solid=False)
        m.quad((-W / 2 + .004, -H / 2 + .02, .0032), (W * .20, -H / 2 + .004, .0032), (W / 2 - .004, H / 2 - .004, .0032), (-W / 2 + .004, H / 2 - .004, .0032), '#e6dec7', PLAIN, solid=False)
        for x in (-1, 1): m.ball(.0050, K['red' if x < 0 else 'blue'], METAL, (x * (W / 2 - .014), H / 2 - .012, .006), .6, 8, 5, solid=False)
        grass = lambda: [s([(-.135 + i * .024, -.082), (-.128 + i * .024, -.062)], 'green') for i in range(8)]
        if what == 'house':
            L([(-.075, -.07), (-.075, .015), (.035, .015), (.035, -.07), (-.075, -.07)], 'brown'); L([(-.090, .012), (-.020, .068), (.052, .012)], 'red'); scrawl(m, -.066, .017, .028, .036, 7, K['red'], z=z); L([(-.03, -.07), (-.03, -.03), (-.008, -.03), (-.008, -.07)], 'blue'); ring(.095, .055, .017, 'yellow')
            [s([(.095 + .024 * math.cos(a), .055 + .024 * math.sin(a)), (.095 + .036 * math.cos(a), .055 + .036 * math.sin(a))], 'yellow') for a in np.arange(0, TAU, TAU / 8)]; grass()
        elif what == 'boat':
            L([(-.085, -.02), (-.055, -.058), (.055, -.058), (.09, -.02), (-.085, -.02)], 'brown'); s([(0, -.02), (.002, .075)], 'brown'); L([(.004, .07), (.062, .0), (.004, .0)], 'red'); scrawl(m, .008, .004, .046, .030, 5, K['red'], z=z); [s([(-.13 + i * .043, -.068), (-.118 + i * .043, -.060), (-.100 + i * .043, -.072)], 'blue') for i in range(6)]
        elif what == 'cat':
            ring(-.045, .028, .028, 'black'); L([(-.068, .046), (-.066, .074), (-.050, .057)], 'black'); L([(-.040, .057), (-.024, .074), (-.022, .046)], 'black'); ring(.028, -.018, .052, 'black', .62); s([(.076, -.006), (.105, .02), (.098, .058), (.112, .066)], 'black'); [s([(q, -.044), (q - .002, -.076)], 'black') for q in (-.002, .014, .044, .058)]
            [s([(-.045 + g * .012, .022), (-.045 + g * .048, .022 + e)], 'black', .0032) for g in (-1, 1) for e in (-.008, .008)]; [s([(-.056 + q, .034), (-.053 + q, .037)], 'green', .008) for q in (0, .020)]
        elif what == 'tree':
            L([(-.012, -.075), (-.008, -.01)], 'brown', .011); L([(.010, -.075), (.006, -.01)], 'brown', .011); scrawl(m, -.06, .0, .06, .068, 11, K['green'], z=z); ring(0, .032, .062, 'green', .72); [ring(x, y, .0055, 'red', n=6) for x, y in ((-.035, .03), (.0, .055), (.03, .022), (.012, .006))]; grass()
        elif what == 'fish':
            for x, y, c, q in ((-.045, .03, 'orange', 1), (.052, -.036, 'blue', -1)): ring(x, y, .042, c, .45); L([(x - q * .040, y), (x - q * .066, y + .019), (x - q * .066, y - .019), (x - q * .040, y)], c); s([(x + q * .022, y + .005), (x + q * .025, y + .007)], 'black', .007); [s([(x + e, y - .013), (x + e + .006, y + .013)], c, .0035) for e in (-.014, 0, .013)]
        elif what == 'family':
            for x, h, c in ((-.085, .085, 'blue'), (-.028, .076, 'red'), (.03, .055, 'green'), (.075, .040, 'orange')):
                y = -.078; ring(x, y + h + .014, .013, 'black', n=9); s([(x, y + h), (x, y + h * .42)], c, .009); s([(x, y + h * .42), (x - .012, y)], c); s([(x, y + h * .42), (x + .012, y)], c); s([(x - .022, y + h * .62), (x, y + h * .84)], c); s([(x + .022, y + h * .62), (x, y + h * .84)], c)
        elif what == 'church':
            L([(-.03, -.075), (-.03, .03), (.0, .085), (.03, .03), (.03, -.075)], 'black'); s([(-.03, .03), (.03, .03)], 'black'); L([(.03, -.02), (.11, -.02), (.11, -.075), (-.03, -.075)], 'black'); s([(-.012, .0), (-.008, .018), (.008, .018), (.012, .0), (-.012, .0)], 'yellow', .007); [s([(q, -.03), (q, -.055)], 'blue', .008) for q in (.052, .072, .092)]
            [s([(-.10 + a, .05 + b), (-.09 + a, .056 + b), (-.08 + a, .05 + b)], 'black', .0035) for a, b in ((0, 0), (.022, .016), (-.02, .022))]
        else:                                                 # the bus
            L([(-.10, -.045), (-.10, .035), (.085, .035), (.10, .0), (.10, -.045), (-.10, -.045)], 'red'); scrawl(m, -.094, -.040, .092, -.012, 13, K['red'], z=z); [L([(x, -.002), (x, .024), (x + .030, .024), (x + .030, -.002), (x, -.002)], 'blue') for x in (-.085, -.042, .001, .044)]; [ring(x, -.052, .016, 'black') for x in (-.055, .055)]; s([(-.13, -.071), (.13, -.069)], 'brown')


def boatname(m, rng, text, c='#3d4a55'):
    """Painted on the quay wall by whoever ties up there, and under it the ring."""
    r = own(rng); wall = rgb('#8f8672'); k = r.uniform(0, 40); gone = lambda V: np.clip(.10 + 1.5 * (fbm(V * 2.6 + k, 3) - .42) + .8 * (noise(V * (17, 17, 17) + k) - .55), .04, .90)[..., None]
    lettered(m, text, 0, 0, .28, lambda V: rgb(c) * (1 - gone(V)) + wall * gone(V), .006, .16)
    with m.at((0, -.62, 0)):
        m.box((.11, .11, .016), IRONB, METAL, .004, pos=(0, 0, .010), solid=False, fine=True); m.tube(loop(.030, 11, 'yz', (0, 0, .030)), .0115, IRONB, METAL, 7, solid=False); nail(m, (.036, .036, .018), 2, 1, .008, IRONL); nail(m, (-.036, -.036, .018), 2, 1, .008, IRONL)
        with m.at((0, -.024, .046), pitch=-9): m.tube(loop(.088, 23, 'xy', (0, -.080, 0)), .0135, IRONB, METAL, 8, solid=False)


# ---- the noon bus ----
def busstop(m, rng):
    """An iron post in a lump of cement, and a plate you could read from either side."""
    r = own(rng); g = '#4d6a5c'; j0 = len(m.P); R = lambda y: .030
    m.lathe([(.17, -.05), (.165, .035), (.12, .060), (0, .066)], '#8d877a', STONE, 14, solid=False); m.lathe([(.043, .05), (.043, .16), (.034, .185), (.030, .19), (.030, 2.66), (.036, 2.665), (.036, 2.69), (.022, 2.715), (0, 2.722)], g, PAINT, 14, solid=True)
    for a, b in ((.20, .24), (1.05, 1.08)): band(m, R, a, b, g, 14, .006)
    c, d, e = '#2f5a78', '#e6dcc2', '#a8452e'
    with m.at((.262, 2.40, 0)):                               # the plate, folded over the post's two clips
        m.box((.46, .36, .005), c, METAL, 0, solid=False)
        for s in (0, 180):
            with m.at(yaw=s):
                m.quad((-.212, -.162, .0034), (.212, -.162, .0034), (.212, .162, .0034), (-.212, .162, .0034), d, METAL, solid=False); m.quad((-.196, -.146, .0044), (.196, -.146, .0044), (.196, -.052, .0044), (-.196, -.052, .0044), e, METAL, solid=False)
                lettered(m, 'BUS', 0, -.020, .150, say('#263c4c'), .0046, .17, 1.15); lettered(m, 'LOW TOWN', 0, -.120, .046, say(d), .0056, .15)
                for x, y in ((-.216, .166), (.216, .166), (-.216, -.166), (.216, -.166)): nail(m, (x * .97, y * .96, .003), 2, 1, .006, IRONB)
    for y in (2.27, 2.53): m.box((.09, .030, .014), g, METAL, .003, pos=(.030, y, 0), solid=False, fine=True); band(m, R, y - .018, y + .018, g, 14, .005)
    if wet(m): rusty(m, j0, .30, 14)


def timetable(m, rng, w=.40, h=.55):
    """Behind glass once. There was only ever the one bus, and somebody has had their say about it."""
    r = own(rng); m.quad((-w / 2, -h / 2, .008), (w / 2, -h / 2, .008), (w / 2, h / 2, .008), (-w / 2, h / 2, .008), '#dfd3b4', PLAIN, solid=False); pr.frame(m, w, h, '#4d6a5c', .036, .034, 'plain'); z, c = .0092, '#3b3a38'; k = say(c)
    lettered(m, 'TIMES OF', 0, .205, .026, k, z, .15); lettered(m, 'THE BUS', 0, .150, .042, say('#a8452e'), z, .15); stroke(m, [(-.17, .136), (.17, .136)], .0030, z, c)
    for i, (a, b) in enumerate((('UPPER ST.', '11.40'), ('MARKET', '11.47'), ('LOWER ST.', '11.49'), ('LANDING', '12.00'), ('DAM ROAD', '12.17'), ('HILL FARM', '12.28'))):
        y = .102 - i * .040; lettered(m, a, -.075, y, .0165, k, z, .15, .95); lettered(m, b, .125, y, .0165, k, z, .15, .95); stroke(m, [(-.17, y - .010), (.17, y - .010)], .0010, z, '#8d8468')
    lettered(m, 'SUNDAYS NONE', 0, -.168, .017, k, z, .15); written(m, 'late', .02, -.225, .026, .0042, z + .001, '#5a4a7a', run=.10); written(m, 'late', -.12, -.236, .020, .0036, z + .001, INKED, run=-.06)


# ---- water ----
def trough(m, rng, W=2.0, D=.60, H=.55):
    """Cut from one stone. The lip is worn where the horses' necks went, and it still catches what the wall lets go."""
    r = own(rng); t, c = .10, tint(STN, r, .9, 1.0); lip = lambda x: -.030 * np.exp(-((x + .35) / .30) ** 2) - .020 * np.exp(-((x - .50) / .26) ** 2)
    prof = np.array([(0, .070), (0, H * .5), (0, H - .03), (.022, H), (t - .022, H), (t, H - .03), (t, .22)])          # how far in from the outside, how high
    for yaw, L, B, sag in ((0, W, D, 1), (180, W, D, 0), (90, D, W, 0), (-90, D, W, 0)):          # one stone: each side runs into the next along the mitre
        cy, sy = math.cos(math.radians(yaw)), math.sin(math.radians(yaw))
        def f(u, v):
            q = prof[np.round(v * 6).astype(int)]; x = (np.sin((u - .5) * math.pi) * .5) * (L - 2 * q[..., 0]); z = B / 2 - q[..., 0]; y = q[..., 1]; up = np.clip((y - H * .8) / (H * .12), 0, 1); X, Z = x * cy + z * sy, z * cy - x * sy
            y = y + up * (sag * lip(x) * (1 - np.clip(np.abs(2 * x / L), 0, 1) ** 8) - .052 * np.clip(1.25 - np.hypot(X - W / 2, Z - D / 2) / .080 - .5 * noise(np.stack([X * 40, y * 40, Z * 40], -1)), 0, 1)); return np.stack([x, y, z], -1)          # and one corner a cart has been at
        with m.at(yaw=yaw): m.grid(f, 34, 6, lambda V: c * (.86 + .28 * fbm(V * 5, 3))[..., None], STONE, solid=False)
        if m.N[-1].mean((0, 1)) @ (m.stack[-1][0] @ np.array([0, 1, 0])) < 0: m.N[-1] = -m.N[-1]          # the rim at least looks up
    m.quad((-W / 2, .070, -D / 2), (W / 2, .070, -D / 2), (W / 2, .070, D / 2), (-W / 2, .070, D / 2), c * .6, STONE, (0, -1, 0), solid=False)
    m.box((W, H, D), c, STONE, pos=(0, H / 2, 0)); pr.drop(m, .02); m.quad((-W / 2 + t, .23, D / 2 - t), (W / 2 - t, .23, D / 2 - t), (W / 2 - t, .23, -D / 2 + t), (-W / 2 + t, .23, -D / 2 + t), c * .5, STONE, (0, 1, 0), solid=False)
    with m.at((W / 2 - .001, .262, -.09), roll=-90): m.lathe([(.034, 0), (.034, .003), (.026, .005)], c * .42, STONE, 16, solid=False); pr.turned(m, [(.0215, 0), (.0215, .030), (.0190, .036), (0, .037)], pr.OAK, 14, solid=False)          # the plug it was emptied by
    silt(m, -W / 2 + t, -D / 2 + t, W / 2 - t, D / 2 - t, r, .05, 'lb', 14, .0, y=.24)
    for x in (-W / 2 + .30, W / 2 - .30): m.box((.26, .10, D + .10), tint(STN2, r), STONE, .025, pos=(x, .02, 0), solid=False)


def tub(m, rng, s=2.1):
    with m.at(scale=s): pr.bucket(m, rng, bail=False)
    R = lambda y: (.105 + .035 * y / .24) * s; w, y0, y1, k = .0345 * s, .2360 * s, .2850 * s, .0095 * s; arc = lambda x, y, a: [(x + k * math.cos(q), y + k * math.sin(q)) for q in np.linspace(a, a + math.pi / 2, 5)]
    for i in (0, 6):                                          # two staves left long, and a hole through each to lift it by
        a = (i + .5) * TAU / 12; pr.holed(m, [(-w, y0), (w, y0), *arc(w - k, y1 - k, 0), *arc(-w + k, y1 - k, math.pi / 2)], (0, .2625 * s), .0205 * s, .0070 * s, lambda x, y, q, a=a: ((R(y) - .007 * s + q * .007 * s) * np.cos(a - x / R(y)), y, (R(y) - .007 * s + q * .007 * s) * np.sin(a - x / R(y))), tint(OAK, rng, .85, 1.05), WOOD, True)


def linen(m, r, W, D, h, c, wob=60):
    """A heap of washing: folds over folds."""
    k = r.uniform(0, 40)
    m.grid(lambda u, v: (lambda x, z, e: np.stack([x * W / 2, h * np.clip(1 - e ** 2.2, 0, 1) ** .6 * (.75 + .5 * noise(np.stack([x * 2.6 + k, x * 0, z * 2.6], -1))) + .012 * np.sin(x * 14 + 4 * noise(np.stack([x * 3, x * 0 + k, z * 3], -1)) * TAU / 2), z * D / 2], -1))(*(lambda a, q: (q * np.cos(a), q * np.sin(a), q))(u * TAU, 1 - v)), 40, 14, lambda V: rgb(c) * (.80 + .34 * fbm(V * 19 + k, 2))[..., None], CLOTH, True, solid=False)


def washplace(m, rng, W=2.44, D=1.08):
    """An arch under the street where the row did its washing: a copper in brick to boil it, tubs to rinse it. Its middle on the floor in the wall's face, going back to -D."""
    r = own(rng); wt = wet(m)
    m.box((W, .12, D + .30), STN2, STONE, .012, pos=(0, -.035, -D / 2 + .16)); m.grid(lambda u, v: np.stack([(u - .5) * (W - .02), .02 + v * (1.90 + 1.1 * np.sqrt(np.clip(1 - ((u - .5) * (W - .02) / 1.25) ** 2, 0, 1)) - .01), 0 * u - D + .006], -1), 24, 26, lambda V: mix('#5d5548', mix('#8d8573', '#d3c9ae', np.clip(1.7 * (fbm(V * 2.4 + 5, 3) - .28), 0, 1)[..., None]), (np.clip((2.35 - V[..., 1] + 1.1 * (fbm(V * 3.1 + 9, 3) - .5)) * 1.6, .06, 1) * (1 - .62 * np.exp(-((V[..., 0] + .98) / .30) ** 2 - (np.clip(1.95 - V[..., 1], 0, 9) / .5) ** 2)))[..., None]), PLASTER, solid=False)          # limewashed as high as a brush would reach, and sooted where the pipe goes in
    x0, B, H = -.72, .86, .78; bz = -D + .02 + B / 2         # the copper
    m.box((B - .03, H - .02, B - .03), '#7d7160', STONE, 0, pos=(x0, H / 2, bz), solid=True); n = 10; bh = H / n
    for i in range(n):
        for yaw, L in ((0, B), (90, B)):
            with m.at((x0, 0, bz), yaw=yaw):
                q = -L / 2 - (.105 if i % 2 else 0)
                while q < L / 2 - .02:
                    a, b = max(q, -L / 2), min(q + .21, L / 2); q += .21
                    if b - a < .03 or yaw == 0 and i in (1, 2, 3) and b > -.13 and a < .13: continue
                    m.box((b - a - .012, bh - .012, .05), tint(['#a8634a', '#8f5a44', '#98553f'][int(r.integers(3))], r, .72, 1.04), STONE, .003, pos=((a + b) / 2, (i + .5) * bh, L / 2 - .025), solid=False)
    m.box((.27, .235, .02), IRONB, METAL, .004, pos=(x0, .195, bz + B / 2 - .012), solid=False, fine=True); m.box((.20, .165, .012), IRONL, METAL, .004, pos=(x0 - .005, .195, bz + B / 2 + .004), solid=False, fine=True); rod(m, [(x0 + .06, .20, bz + B / 2 + .010), (x0 + .085, .205, bz + B / 2 + .035), (x0 + .05, .21, bz + B / 2 + .042)], .006, IRONL)
    ring = np.linspace(0, TAU, 33); hole = .315; C_ = tint('#a59b88', r)
    m.grid(lambda u, v: (lambda a, k: np.stack([x0 + a[0] + (np.clip(a[0] * 1.45, -B / 2 - .015, B / 2 + .015) - a[0]) * v, 0 * v + H + .012, bz + a[1] + (np.clip(a[1] * 1.45, -B / 2 - .015, B / 2 + .015) - a[1]) * v], -1))((hole * np.cos(u * TAU), hole * np.sin(u * TAU)), 0), 32, 1, C_, STONE, True, solid=False)
    for s, yaw in ((1, 0), (1, 90), (1, 180), (1, -90)):
        with m.at((x0, H, bz), yaw=yaw): m.box((B + .03, .045, .02), C_, STONE, .004, pos=(0, -.010, B / 2 + .006), solid=False)
    for yaw in (0, 90, 180, 270):                             # the slab's corners, past where the ring of it reaches
        with m.at((x0, H + .0110, bz), yaw=yaw): m.quad((.10, 0, B / 2 + .015), (B / 2 + .015, 0, B / 2 + .015), (B / 2 + .015, 0, .10), (hole * .72, 0, hole * .72), C_, STONE, (0, 1, 0), solid=False)
    with m.at((x0, H, bz)): m.lathe([(hole + .030, .014), (hole + .028, .024), (hole + .004, .022), (hole - .004, .0), (hole - .02, -.18), (hole - .10, -.32), (0, -.36)][:3], '#a5623c', METAL, 30, solid=False); m.lathe([(hole + .004, .022), (hole - .004, .0), (hole - .02, -.18), (hole - .10, -.32), (0, -.36)], '#7a4a30', METAL, 30, solid=False, flip=False)
    with m.at((x0 + .16, H + .032, bz + .03), yaw=14):        # its lid, pushed half off
        for i in range(4): x = -.27 + .135 * (i + .5); L = 2 * math.sqrt(.325 ** 2 - x * x); m.box((.131, .022, L), tint(PINE, r, .8, 1.0), WOOD, .004, pos=(x, .011, 0), solid=False)
        for z in (-.15, .15): m.box((.46, .022, .05), tint(PINE, r, .75, .9), WOOD, .004, pos=(0, .032, z), solid=False)
        with m.at((0, .043, 0), yaw=90): rod(m, [(-.07, 0, 0), (-.05, .035, 0), (.05, .035, 0), (.07, 0, 0)], .010, OAK, WOOD, 8)
    m.tube([(x0 - .26, H, bz - .30), (x0 - .26, 1.86, bz - .30), (x0 - .26, 1.96, -D + .06), (x0 - .26, 1.98, -D - .04)], .062, IRONB, METAL, 12, solid=False); m.lathe([(.098, 0), (.098, .03), (.062, .05)], IRONB, METAL, 14, solid=False); m.P[-1] = m.P[-1] + m.stack[-1][0] @ np.array([x0 - .26, H + .012, bz - .30])          # smoke out through the back
    with m.at((.36, .025, -.58), yaw=20): tub(m, r, 2.2)
    with m.at((.93, .025, -.36), yaw=-35): tub(m, r, 1.85)
    with m.at((.345, .16, -.60), yaw=6, pitch=-24):           # the board they scrubbed on
        for s in (-1, 1): m.box((.030, .62, .022), tint(PINE, r), WOOD, .005, pos=(s * .165, .31, 0), solid=False, fine=True)
        for y, h in ((.575, .06), (.20, .035)): m.box((.31, h, .018), tint(PINE, r), WOOD, .004, pos=(0, y, 0), solid=False)
        m.grid(lambda u, v: np.stack([(u - .5) * .31, .215 + v * .33, .004 + .0065 * np.sin(v * TAU * 14)], -1), 1, 84, '#8f979a', METAL, True, solid=False)
    with m.at((.95, .025, -.88)): pr.basket(m, r, .25, .20)
    with m.at((.95, .165, -.88)): j = len(m.P); linen(m, r, .43, .43, .16, '#d8cfb8'); m.woven(j)
    sy = 1.42; m.box((1.02, .026, .20), tint(PINE, r, .8, .95), WOOD, .005, pos=(.62, sy, -D + .11), solid=True, fine=True)
    for x in (.26, .98): m.box((.024, .17, .024), IRONB, METAL, .003, pos=(x, sy - .095, -D + .020), solid=False); beam(m, (x, sy - .16, -D + .03), (x, sy - .02, -D + .17), .020, .020, IRONB, None, .003, kind=METAL)
    for i, (x, a) in enumerate(((.20, 8), (.285, -14), (.24, 40))): 
        with m.at((x, sy + .013 + (.036 if i == 2 else 0), -D + .10), yaw=a): m.box((.075, .034, .048), ['#c9b57e', '#b7a56f', '#cdbd8a'][i], PLAIN, .008, pos=(0, .017, 0), solid=False, fine=True)          # hard yellow soap, by the bar
    for x in (.50, .60, .86):
        j = len(m.P)
        with m.at((x, sy + .013, -D + .10)): pr.jar(m, r, 1.15)
        if x == .60:
            for l in 'PNCKSG': del getattr(m, l)[j:]          # that one can be taken: see retaining()
    with m.at((1.0, 1.30, -D + .012)): nail(m, (0, 0, 0), 2, 1, .006, IRONB)
    if wt: silt(m, -.24, -D + .02, W / 2, -D + .55, r, .05, 'br', 12, .3, y=.026)


# ---- where the grain went ----
def lantern_wheel(m, L=.35, c=WOODC):
    """The little wheel that a big one's pegs turn: ten staves between two boards, along y."""
    for s in (-1, 1): m.lathe([(.05, s * L / 2 - .025), (.24, s * L / 2 - .025), (.24, s * L / 2 + .025), (.05, s * L / 2 + .025)], WOODL, WOOD, 20, solid=False)
    for i in range(10): a = i * math.pi / 5; m.tube([(.20 * math.cos(a), -L / 2 + .02, .20 * math.sin(a)), (.20 * math.cos(a), L / 2 - .02, .20 * math.sin(a))], .024, c, WOOD, 7, solid=False)


def crown(m):
    """The wheel at the top of a mill's great shaft, pegs upward, for whatever else wants turning."""
    for k in range(2):                                        # the rim: two layers of sawn felloes, each across the other's joints, pegged together
        for i in range(6):
            a = (i + .5 * k) * TAU / 6
            with m.at((0, .030 + .060 * k, 0)): pr.felloe(m, .66, .81, .0592, a + .0025, a + TAU / 6 - .0025, tint(WOODL, np.random.default_rng(40 + i + 6 * k), .84, 1.06), kind=WOOD)
            for q in (-.055, .055):
                for r_ in (.695, .785): m.lathe([(.0095, .1195), (.0095, .1218), (.0070, .1228), (0, .1228)], WOODD, WOOD, 8, solid=False) if k else m.lathe([(.0095, .0005), (.0095, -.0022), (0, -.0024)], WOODD, WOOD, 8, solid=False); m.P[-1] = m.P[-1] + m.stack[-1][0] @ np.array([r_ * math.cos(a + q), 0, r_ * math.sin(a + q)])
    for i in range(37):
        with m.at(yaw=(i + .5) * 360 / 37): m.box((.10, .175, .055), WOODD, WOOD, .010, pos=(.74, .2075, 0), solid=False, fine=True); m.box((.062, .034, .036), WOODD, WOOD, .003, pos=(.74, -.0165, 0), solid=False, fine=True); m.box((.088, .010, .010), WOODL, WOOD, .002, pos=(.74, -.0062, 0), solid=False, fine=True)          # a peg, its tail through the rim, and a pin across that
    for i in range(3):
        with m.at(yaw=i * 60 + 20): m.box((1.42, .09, .11), WOODC, WOOD, .012, pos=(0, .06, 0), solid=False, fine=True)
    m.lathe([(.10, -.03), (.17, -.02), (.17, .15), (.10, .16)], IRONB, METAL, 16, solid=False)


def hoist(m, rng, shaft, tie, sack, rail):
    """How a sack got up to the loft: a crown wheel on the great shaft turns a drum, and the rope goes over a pulley and down. shaft: (x, y, z) of the wheel; tie: the pulley's timber (x, underside, z); sack: how high it hangs; rail: where the slack is made fast."""
    r = own(rng); x, y, z = shaft; X, T, Z = tie; Y = y + .34; c = lambda: tint('#b59a6a', r, .95, 1.05)
    with m.at((x, y, z), yaw=5): crown(m)
    with m.at((x + .74, Y, z), roll=90): lantern_wheel(m, .34)
    m.tube([(x + .50, Y, z), (X + .44, Y, z)], .050, WOODC, WOOD, 12, solid=False); top = T - .08; beam(m, (x + .10, top, z), (X + .52, top, z), .14, .16, WOODD, r)
    for q in (x + 1.04, X + .33): m.box((.07, top - Y + .16, .16), tint(WOODD, r), WOOD, .008, pos=(q, (top + Y - .16) / 2, z), solid=False, fine=True)
    with m.at((X, Y, z), roll=90):                            # the drum, and the turns still on it
        m.lathe([(.05, -.19), (.17, -.19), (.17, -.165), (.11, -.165), (.11, .165), (.17, .165), (.17, .19), (.05, .19)], WOODL, WOOD, 20, solid=False)
        a = np.linspace(0, TAU * 6, 6 * 18); m.tube(np.stack([.122 * np.cos(a), -.10 + a / TAU * .026, .122 * np.sin(a)], 1), .0125, c(), LAID, 7, solid=False)
    py = T - .30
    for s in (-1, 1): m.box((.020, .40, .075), IRONB, METAL, .004, pos=(X + s * .045, T - .16, Z), solid=False, fine=True)
    with m.at((X, py, Z), roll=90): m.lathe([(.02, -.028), (.095, -.028), (.080, -.010), (.080, .010), (.095, .028), (.02, .028)], IRONL, METAL, 20, solid=False); m.lathe([(0, -.062), (.013, -.062), (.013, .062), (0, .062)], IRONB, METAL, 8, solid=False)
    d = np.array([Z - z, py - Y]); L = math.hypot(*d); n = np.array([-d[1], d[0]]) / L          # off the top of one, over the top of the other
    a0 = math.atan2(n[1], n[0]); arc = np.linspace(a0, 0, 7); over = [(X, py + .092 * math.sin(q), Z + .092 * math.cos(q)) for q in arc]
    neck = sack + .66; m.tube([(X, Y + .134 * n[1], z + .134 * n[0]), *over, (X, py - .3, Z + .092), (X, neck, Z + .092)], .0125, c(), LAID, 8, solid=False)
    with m.at((X, sack, Z + .092), yaw=33): pr.sack(m, r)
    m.tube(np.stack([X + .012 * np.cos(np.linspace(0, TAU * 3, 40)) * 2.6, neck + .02 + np.linspace(0, .045, 40), Z + .092 + .012 * np.sin(np.linspace(0, TAU * 3, 40)) * 2.6], 1), .0105, c(), LAID, 6, solid=False)
    m.tube(curve([(X + .07, neck + .55, Z + .085), (X + .02, neck + .1, Z * .55 + rail[2] * .45), (rail[0], rail[1] + .03, rail[2] + .03), (rail[0] + .01, rail[1] - .10, rail[2] - .05), (rail[0] - .01, rail[1] - .55, rail[2] - .05)], 8), .0085, c(), LAID, 6, solid=False)          # and a line to pull it in by, over the rail


def chute(m, rng, a, b, floor, w=.26):
    """Boards on edge round a slope, from a down to b, through the floor on the way."""
    r = own(rng); a, b = np.asarray(a, float), np.asarray(b, float); d = b - a; L = np.linalg.norm(d); hyp = np.hypot(d[0], d[2])
    with m.at((a + b) / 2, yaw=math.degrees(math.atan2(d[0], d[2])), pitch=math.degrees(math.atan2(-d[1], hyp))):
        m.box((w, .018, L), tint(PINE, r), WOOD, .003, pos=(0, -.10, 0), solid=False, fine=True); m.box((w, .018, L * .62), tint(PINE, r), WOOD, .003, pos=(0, .10, L * .19), solid=False, fine=True)
        for s in (-1, 1): m.box((.018, .218, L), tint(PINE, r), WOOD, .003, pos=(s * (w / 2 + .009), 0, 0), solid=False, fine=True)
        for q in (-.44, .02, .44): m.box((w + .052, .026, .05), tint(WOODC, r), WOOD, .004, pos=(0, -.120, q * L), solid=False); [m.box((.016, .24, .05), tint(WOODC, r), WOOD, .003, pos=(s * (w / 2 + .026), 0, q * L), solid=False) for s in (-1, 1)]
    t = (a[1] - floor) / (a[1] - b[1]); p = a + d * t; k = .13 / max(1e-3, abs(d[1]) / L)
    with m.at((p[0], floor + .012, p[2]), yaw=math.degrees(math.atan2(d[0], d[2]))):
        for s in (-1, 1): m.box((.055, .024, 2 * k + .11), tint(WOODC, r), WOOD, .004, pos=(s * (w / 2 + .055), 0, 0), solid=False, fine=True); m.box((w + .16, .024, .055), tint(WOODC, r), WOOD, .004, pos=(0, 0, s * (k + .03)), solid=False, fine=True)


# ---- the chemist's window ----
def globes(m, rng, W=1.0, cs=('#a8402f', '#2f7d5a')):
    """Every chemist had them in the window, great stoppered bottles of coloured water, so you could find the door if you couldn't read. On a board that stands out from the sill, z = 0 the wall."""
    r = own(rng); m.box((W, .028, .27), tint(OAK, r), WOOD, .007, pos=(0, -.014, .055), solid=False, fine=True)
    for x in (-W / 2 + .14, W / 2 - .14): m.box((.026, .15, .022), OAK, WOOD, .004, pos=(x, -.100, .011), solid=False); beam(m, (x, -.165, .018), (x, -.030, .150), .024, .024, OAK, r)
    for i, c in enumerate(cs):
        with m.at((-W * .24 + i * W * .48, 0, .062)):
            m.lathe([(.048, 0), (.052, .006), (.030, .020), (.024, .034), *[tuple(q[:2]) for q in np.asarray(curve([(.034, .040, 0), (.074, .068, 0), (.098, .120, 0), (.080, .176, 0), (.036, .222, 0), (.022, .254, 0)], 4))], (.021, .300), (.030, .306), (.030, .313), (.018, .316)], c, GLASS, 30, solid=False)
            m.lathe([(.0165, .312), (.014, .322), (.026, .336), (.031, .358), (.024, .382), (.010, .408), (.005, .430), (0, .434)], mix(c, '#e8e4d4', .35), GLASS, 20, solid=False); m.tube(loop(.0245, 23, 'xz', (0, .249, 0)), .0032, '#b98f3e', METAL, 6, solid=False)


# ---- boats ----
def trestle(m, rng, W=1.62, H=.62):
    r = own(rng); c = '#8f7b63'; m.box((W, .10, .09), tint(c, r), WOOD, .010, pos=(0, H - .05, 0), solid=True, fine=True)
    for x in (-W / 2 + .10, W / 2 - .10):
        for s in (-1, 1):                                     # let into the side of the beam and bolted; cut level where it stands
            h = H - .012; kx, kz = -x * .10 / h, -s * .171 / h; m.box((.055, h, .058), tint(c, r), WOOD, .006, pos=(0, h / 2, 0), solid=False, fine=True); Rm = m.stack[-1][0]; q = pr.local(m, len(m.P) - 1); m.P[-1] = m.P[-1] + np.stack([x * 1.10 + kx * q[..., 1], 0 * q[..., 1], s * .230 + kz * q[..., 1]], -1) @ Rm.T
            n = m.N[-1] @ Rm; n = np.stack([n[..., 0], n[..., 1] - kx * n[..., 0] - kz * n[..., 2], n[..., 2]], -1); m.N[-1] = norm(n) @ Rm.T; pr.nail(m, (x * 1.008, H - .052, s * .0905), 2, s, .012, '#5c6266')
        beam(m, (x * 1.06, .22, -.172), (x * 1.06, .22, .172), .030, .05, c, r)


def upturned(m, rng, L, B, H, color, hull):
    """A boat keel up, its gunwale on y = 0 amidships."""
    with m.at((0, H + .035, 0), roll=180): hull(m, L, B, H, color, own(rng))


def woodpile(m, rng, W=1.0, H=.50, L=.35):
    """Split and stacked, ends out."""
    r = own(rng); y, j = .045, 0
    while y < H:
        x = -W / 2 + .05 + .045 * (j % 2)
        while x < W / 2 - .04:
            q = r.uniform(.040, .056)
            if y < H - .10 or r.random() < .72:
                with m.at((x, y + r.normal(0, .004), L / 2 + r.normal(0, .012)), roll=r.uniform(0, 360), yaw=r.normal(0, 1.5)): pr.billet(m, r, L + r.normal(0, .012), q * 1.22)
            x += q * 1.92
        y += .083; j += 1
    m.box((W, H * .9, L * .9), WOODC, WOOD, pos=(0, H * .45, 0)); pr.drop(m, .03); m.quad((-W / 2 + .11, .0, .06), (W / 2 - .13, .0, .06), (W / 2 - .13, H * .8, .06), (-W / 2 + .11, H * .8, .06), '#1c140e', PLAIN, solid=False)
