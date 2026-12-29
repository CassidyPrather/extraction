"""What the fronts of the houses carry: rain gutters and their pipes, the iron that ties the floors to the walls, a number, a bell, a slot for letters,
something growing. `dress` is called for each side of each house, in that wall's own frame: x along it, y up from the doorstep, z = 0 on the plaster.
Every house has dice of its own here, so nothing moves anything in the town."""
import math
import numpy as np
from kit import *
import props as pr
import rooms
from props import IRONB, IRONL, BRASS, TAU, curve, loop, rod, strap, tint

O = dict(solid=False); ZINC, NAVY, CLAY, VINE = '#7f888b', '#24456a', '#a65f42', '#66543f'
SLOPE = math.tan(math.radians(31)); OVER = .5
DATES = {4: '1784', 10: '1802', 22: '1791', 34: '1826', 44: '1779', 13: '1810'}          # over the doors of the ones with something to be proud of
VINES = {5: 1, 9: 1, 12: -1, 31: 1, 41: 1, 46: -1}                                   # which way it was trained along the front
LOST = {1: 'pipe', 8: 'gutter', 21: 0, 14: 'pipe', 20: 'gutter', 34: 'pipe', 43: 'gutter', 46: 'pipe', 50: 0}          # what of the gutter has come away
NUMBER = {**{s: 2 * s - 1 for s in range(1, 8)}, 8: 2, 9: 4, 10: 6, 12: 8, 13: 10, 14: 12, 20: 1, 21: 2, 22: 3, 23: 4, **{s: s - 29 for s in range(30, 36)}, 40: 1, 41: 2, **{s: s - 40 for s in range(43, 48)}, 50: 1}
STREETS = {1: ((0, 0, 'UPPER STREET', 0),), 7: ((0, 1, 'UPPER STREET', 0),), 14: ((0, 0, 'UPPER STREET', 0),), 23: ((0, 1, 'MARKET SQUARE', 0),), 22: ((0, 0, 'MARKET SQUARE', 0),), 31: ((0, 1, 'LOWER STREET', 0),),
           33: ((0, 0, 'TO THE QUAY', -1),), 34: ((0, 0, 'LOWER STREET', 0), (0, 1, 'TO THE QUAY', 1)), 41: ((0, 1, 'LONG HILL', 0),), 44: ((0, 0, 'LONG HILL', 0),), 50: ((0, 1, 'THE QUAY', 0),)}          # side, which end of it, and the arrow
DRY = {3, 6, 9, 12, 23, 31, 33, 41, 44}                                               # who never had one: the rain ran off the tiles


def channel(m, l, r, rng, ends=(0, 0)):
    """A length of half-round gutter from x = 0 to l, its rim at y = 0."""
    c = tint(ZINC, rng, .82, 1.08); a = lambda v: math.pi * (1 + v)
    m.grid(lambda u, v: np.stack([l * u, r * np.sin(a(v)), r * np.cos(a(v))], -1), 3, 8, c, METAL, two_sided=True, **O)
    m.tube([(0, 0, r), (l / 2, 0, r), (l, 0, r)], .0065, c, METAL, 6, **O)          # a rolled bead along the front edge
    m.grid(lambda u, v: np.stack([.045 * u, (r + .004) * np.sin(a(v)), (r + .004) * np.cos(a(v))], -1), 1, 8, c * .8, METAL, two_sided=True, **O)
    for x, s, e in ((0, -1, ends[0]), (l, 1, ends[1])):
        if not e: continue
        p = np.array([(x, r * math.sin(q), r * math.cos(q)) for q in np.linspace(math.pi, TAU, 9)])
        for k in (s, -s): m.tris([[(x, 0, 0), p[i], p[i + 1]] for i in range(8)], [[(k, 0, 0)] * 3] * 8, c * .9, METAL, **O)


def rainwater(m, L, H, seed, rng, ground, on):
    """Along one eave: the gutter on its brackets, and a pipe at the corner it runs to."""
    lost = LOST.get(seed); r = .056; y0, z = H - OVER * SLOPE - .062, OVER + .025 + r + .008; s = VINES.get(seed) or (1 if rng.random() < .5 else -1); j = len(m.P); fall = .006          # it runs down to the pipe, as it must
    at = lambda x: y0 - fall * (x if s > 0 else L - x); A, B = -.33, L + .33; n = max(2, round((B - A) / 1.9)); l = (B - A) / n; px = L - .30 if s > 0 else .30
    for i in range(n):
        x = A + i * l; far = i == (0 if s > 0 else n - 1); e = (i == 0, i == n - 1)
        if lost == 'gutter' and far:                      # the last of its brackets let go, and it hangs by the joint
            q = x + l if s > 0 else x
            with m.at((q, at(q) - .012, z + .01), roll=s * 27.0, yaw=s * 5), m.at((-l if s > 0 else 0, 0, 0)): channel(m, l, r, rng, e)
            continue
        with m.at((x, at(x), z), roll=math.degrees(math.atan2(at(x + l) - at(x), l))): channel(m, l, r, rng, e)
    if lost == 'gutter': A, B = (A + l, B) if s > 0 else (A, B - l)
    k = round((B - A) / .75)
    for i in range(k + 1):
        x = np.interp(i / k, (0, 1), (A + .09, B - .09)); y = at(x)
        strap(m, [(x, y + .050, OVER + .029), (x, y + .004, OVER + .029)] + [(x, y + (r + .0055) * math.sin(a), z + (r + .0055) * math.cos(a)) for a in np.linspace(math.pi, TAU, 5)] + [(x, y + .012, z + r + .002)], .020, (1, 0, 0), IRONB, .004, METAL, 1)
    y = at(px); c = tint(ZINC, rng, .82, 1.0); out = .150; pr_ = .037; neck = curve([(px, y - r + .004, z), (px, y - r - .07, z), (px, y - r - .17, z - .07), (px, y - .52, out + .06), (px, y - .62, out), (px, y - .72, out)], 3)
    m.tube([(px, y - r + .010, z), (px, y - r - .012, z), (px, y - r - .055, z)], [.056, .052, .041], c * .9, METAL, 12, **O); m.tube(neck, pr_, c, METAL, 12, **O)
    g = ground(px, out + .1); foot = g + .17; T = y - .66; k = max(2, round((T - foot) / 1.85)); Y = np.linspace(T, foot, k + 1); stop = k - 1 if lost == 'pipe' else k
    for i in range(stop):
        a, b = Y[i], Y[i + 1]; w = rng.normal(0, .004, 2); m.tube([(px + w[0], a, out), (px + w[1], b - .03, out)], pr_, tint(ZINC, rng, .82, 1.04), METAL, 10, solid=i == k - 1)
        m.tube([(px, a - .055, out), (px, a - .050, out), (px, a + .035, out), (px, a + .040, out)], [.040, .045, .045, .040], c * .86, METAL, 12, **O)
        y_ = a - .13; m.tube([(px, y_ - .012, out), (px, y_ + .012, out)], pr_ + .006, IRONB, METAL, 12, **O)
        for q in (-1, 1): m.box((.030, .024, .006), IRONB, METAL, .001, pos=(px + q * (pr_ + .017), y_, out + .003), solid=False)
        rod(m, [(px, y_, out - pr_), (px, y_, -.02)], .0075, IRONB, METAL, 6)
        if i and rng.random() < .8: pr.rust(m, px + rng.normal(0, .02), y_ - .02, .0036, rng.uniform(.3, .7), .06, rng, on, '#8a5a38', PLASTER)
    if stop == k: m.tube(curve([(px, foot, out), (px, foot - .05, out), (px, foot - .10, out + .05), (px, foot - .125, out + .13)], 4), pr_, c * .92, METAL, 12, **O)          # its shoe throws the water clear of the wall
    elif L > 6: pr.rust(m, px, Y[stop] - .06, .0036, .5, .07, rng, on, '#8a5a38', PLASTER)
    pr.rusty(m, j, .22, 9)


def tie(m, x, y, shape, rng, on, ledge):
    """The end of an iron rod that holds a floor to its wall: a plate too long to pull through. What rust runs from it stops at the ledge below."""
    j = len(m.P); c = tint(IRONB, rng, .85, 1.05); L = .27
    if shape == 'S':
        p = curve([(.055, .150, 0), (.075, .215, 0), (.020, .270, 0), (-.055, .235, 0), (-.060, .140, 0), (0, 0, 0), (.060, -.140, 0), (.055, -.235, 0), (-.020, -.270, 0), (-.075, -.215, 0), (-.055, -.150, 0)], 2)
        m.tube(p + (x, y, .013), np.interp(np.linspace(0, 1, len(p)), [0, .06, .5, .94, 1], [.007, .014, .021, .014, .007]), c, METAL, 6, flat=1, **O)
    else:
        for q in ((-32, 32) if shape == 'X' else (0,)):
            with m.at((x, y, .009 + .010 * (q > 0)), roll=q): m.box((.046, 2 * L, .012), c, METAL, .003, solid=False, fine=True)
    m.box((.062, .062, .016), c * .9, METAL, .004, pos=(x, y, .030), solid=False, fine=True)
    with m.at((x, y, .036), pitch=90): m.lathe([(.019, 0), (.019, .014), (.012, .020), (0, .021)], IRONL, METAL, 6, **O)
    pr.rusty(m, j, .5, 22); fall = y - ledge - .003; pr.rust(m, x, y - .03, .0036, min(rng.uniform(.5, .95), fall - .03), .075, rng, on, '#8c5230', PLASTER)
    for u, v in dict(S=((-.020, .270), (.055, .235)), X=((-.143, .222), (.143, .222)), I=((-.012, .262), (.014, .262)))[shape]: pr.rust(m, x + u + rng.uniform(-.004, .004), y - v, .0036, min(rng.uniform(.18, .5), fall - v), .035, rng, on, '#8c5230', PLASTER)


def number(m, x, y, n, rng, on):
    """White on blue, fired on iron: the one thing on the house that hasn't faded, but for the corners."""
    w = .175 + .055 * (n > 9); j = len(m.P)
    with m.at((x, y, 0), roll=rng.normal(0, 2.5)):
        m.box((w, .150, .007), NAVY, METAL, .003, pos=(0, 0, .005), solid=False, fine=True)
        for a, b, u, v in ((w - .022, .0045, 0, .062), (w - .022, .0045, 0, -.062), (.0045, .1285, w / 2 - .012, 0), (.0045, .1285, .012 - w / 2, 0)): m.quad((u - a / 2, v - b / 2, .0104), (u + a / 2, v - b / 2, .0104), (u + a / 2, v + b / 2, .0104), (u - a / 2, v + b / 2, .0104), '#d9d3c0', PLAIN, (0, 0, 1), solid=False)
        rooms.words(m, str(n), 0, -.043, .086, rooms.say('#e2dccb'), .0106, thick=1.35, wide=1.16)
        for q in (-1, 1): pr.nail(m, (q * (w / 2 - .022), 0, .0085), 2, 1, .0065); pr.rust(m, q * (w / 2 - .022), -.004, .0101, .058, .014, rng, rgb(NAVY), '#7c4a2c'); pr.rust(m, q * (w / 2 - .022), -.074, .0036, rng.uniform(.10, .24), .020, rng, on, '#8c5230', PLASTER)


def street(m, x, y, text, rng, on, arrow=0):
    """The name of the street, on its corner houses, for whoever comes down here not knowing one from another. arrow: which way to the stairs."""
    h = .088; w = sum(pr.capital(c)[1] + .20 if c != ' ' else .46 for c in text) * h * 1.06 + .11 + .20 * bool(arrow); white = '#ddd7c6'
    with m.at((x, y, 0), roll=rng.normal(0, 1.2)):
        m.box((w, .185, .007), NAVY, METAL, .003, pos=(0, 0, .005), solid=False, fine=True)
        for a, b, u, v in ((w - .024, .005, 0, .079), (w - .024, .005, 0, -.079), (.005, .163, w / 2 - .0145, 0), (.005, .163, .0145 - w / 2, 0)): m.quad((u - a / 2, v - b / 2, .0104), (u + a / 2, v - b / 2, .0104), (u + a / 2, v + b / 2, .0104), (u - a / 2, v + b / 2, .0104), white, PLAIN, (0, 0, 1), solid=False)
        rooms.words(m, text, -.10 * arrow, -h / 2, h, rooms.say(white), .0106, thick=1.7, wide=1.06, gap=.20)
        if arrow:
            u = arrow * (w / 2 - .115); v = lambda *q: [(u + arrow * a, b, .0106) for a, b in q]
            m.quad(*v((-.075, -.008), (.020, -.008), (.020, .008), (-.075, .008)), white, PLAIN, (0, 0, 1), solid=False); m.tris([v((.012, -.038), (.075, 0), (.012, .038))], [[(0, 0, 1)] * 3], white, PLAIN, **O)
        for a in (-1, 1):
            for b in (-1, 1): u, v = a * (w / 2 - .030), b * .064; pr.nail(m, (u, v, .0085), 2, 1, .0065); pr.rust(m, u, v - .004, .0101, .05 + .035 * (b > 0), .014, rng, rgb(NAVY), '#7c4a2c')
            pr.rust(m, a * (w / 2 - .03), -.092, .0036, rng.uniform(.10, .26), .022, rng, on, '#8c5230', PLASTER)


def bell(m, x, z, rng):
    """A rod in two eyes with a ring to pull: the wire went through the wall to a bell in the kitchen."""
    j = len(m.P); m.box((.055, .150, .006), BRASS, METAL, .002, pos=(x, 1.52, z + .003), solid=False, fine=True)
    for y in (1.565, 1.475): m.tube(loop(.0105, 9, 'xz', (x, y, z + .018)), .0036, BRASS, METAL, 5, **O)
    m.tube([(x, 1.60, z + .018), (x, 1.25, z + .018)], .0055, IRONL, METAL, 7, **O); m.ball(.010, BRASS, METAL, (x, 1.603, z + .018), 1, 8, 5, **O)
    p = curve([(0, 0, 0), (.026, -.028, 0), (.022, -.062, 0), (0, -.074, 0), (-.022, -.062, 0), (-.026, -.028, 0), (0, 0, 0)], 4); m.tube(p + (x, 1.250, z + .018), .0052, BRASS, METAL, 7, **O)
    for q in (-.062, .062): pr.nail(m, (x, 1.52 + q, z + .006), 2, 1, .005, IRONL)


def slot(m, x, y, z, rng):
    """LETTERS, and under it a flap that no longer shuts."""
    m.box((.270, .082, .005), rgb(BRASS) * .72, METAL, .0018, pos=(x, y, z + .0025), solid=False, fine=True); m.box((.198, .034, .001), '#0f0d0c', PLAIN, 0, pos=(x, y - .004, z + .0052), solid=False)
    with m.at((x, y + .013, z + .007), pitch=-24): m.box((.206, .042, .0032), tint(BRASS, rng, .8, .95), METAL, .001, pos=(0, -.020, 0), solid=False, fine=True)
    m.tube([(x - .107, y + .014, z + .007), (x + .107, y + .014, z + .007)], .0036, BRASS, METAL, 7, **O); rooms.words(m, 'LETTERS', x, y + .0215, .013, rooms.say('#2a2018'), z + .0053, thick=1.3, wide=1.5, gap=.30)
    for q in (-1, 1): pr.nail(m, (x + q * .124, y, z + .005), 2, 1, .0050, IRONL)


def knocker(m, x, y, z, rng):
    """A ring as thick as a thumb, on a rose, and the stud it has worn bright."""
    with m.at((x, y, z), pitch=90): m.lathe([(.040, 0), (.040, .004), (.033, .008), (.020, .012), (.016, .022), (0, .024)], IRONB, METAL, 18, **O)
    p = np.array(loop(1, 25, 'xy')); w = np.interp(-p[:, 1], [-1, 0, 1], [.0050, .0065, .0115]); m.tube(np.column_stack([x + p[:, 0] * .050, y - .046 + p[:, 1] * .054, z + .022 - .004 * p[:, 1] * 0]), w, IRONL, METAL, 9, **O); m.ball(.012, IRONL, METAL, (x, y - .100, z + .004), .8, 9, 5, **O)


def scraper(m, x, y, z, rng):
    """For the mud on your boots, by every door in a town with one street paved."""
    j = len(m.P); c = tint(IRONB, rng, .85, 1.05)
    for s in (-1, 1): rod(m, [(x + s * .125, y - .10, z), (x + s * .125, y + .135, z), (x + s * .134, y + .175, z), (x + s * .160, y + .180, z), (x + s * .166, y + .158, z), (x + s * .150, y + .150, z)], .0085, c, METAL, 7, 4, solid=True)
    m.grid(lambda u, v: np.stack([x + (u - .5) * .25, y + .070 + v * (.055 - .012 * np.sin(u * math.pi) ** 2), z + 0 * u], -1), 8, 1, c, METAL, two_sided=True, solid=True)          # worn hollow in the middle
    m.tube([(x - .125, y + .070, z), (x + .125, y + .070, z)], .006, c, METAL, 6, **O); pr.rusty(m, j, .6, 30)


def tablet(m, x, y, text, rng, stone='#c9b898'):
    m.box((.56, .34, .060), stone, STONE, .014, pos=(x, y, .012), solid=False, fine=True); a = rgb(stone)
    for w, h, u, v in ((.50, .008, 0, .136), (.50, .008, 0, -.136), (.008, .28, .246, 0), (.008, .28, -.246, 0)): m.quad((x + u - w / 2, y + v - h / 2, .0432), (x + u + w / 2, y + v - h / 2, .0432), (x + u + w / 2, y + v + h / 2, .0432), (x + u - w / 2, y + v + h / 2, .0432), a * .55, STONE, (0, 0, 1), solid=False)
    rooms.words(m, text, x, y - .075, .150, lambda V: np.broadcast_to(a * .46, V.shape), .0432, thick=1.25, wide=1.12)


def vent(m, x, y, z, rng):
    """Air for the cellar: a cast plate with two rows of slots let into the footing."""
    j = len(m.P); m.box((.40, .20, .016), IRONB, METAL, .004, pos=(x, y, z + .004), solid=False, fine=True)
    for v in (-.046, .046):
        for i in range(9): u = (i - 4) * .040; m.quad((x + u - .0095, y + v - .034, z + .0128), (x + u + .0095, y + v - .034, z + .0128), (x + u + .0095, y + v + .034, z + .0128), (x + u - .0095, y + v + .034, z + .0128), '#0c0b0a', PLAIN, (0, 0, 1), solid=False)
    pr.rusty(m, j, .55, 24); pr.rust(m, x - .1, y - .09, z + .0012, .15, .06, rng, '#8f836d', '#8c5230'); pr.rust(m, x + .13, y - .09, z + .0012, .10, .05, rng, '#8f836d', '#8c5230')


def growing(m, w, y, rng):
    """On a sill: a trough of dead earth, or two or three pots, with what was in flower the day the water came."""
    def stalks(x, z, h, n):
        for _ in range(n): a, t = rng.uniform(0, TAU), rng.uniform(.4, 1) * h; d = np.array([math.cos(a), 0, math.sin(a) * .5]); rod(m, [(x, y + .10, z), tuple(np.array([x, y + .10 + t * .6, z]) + d * t * .22), tuple(np.array([x, y + .10 + t * .9, z]) + d * t * .60)], np.linspace(.0032, .0012, 7), tint('#6d5a40', rng, .7, 1.2), PLAIN, 4, 3)
    if rng.random() < .5:
        b, c = w - .16, tint(CLAY, rng, .85, 1.1); j = len(m.P)
        for q in (-1, 1): m.box((b, .135, .014), c, STONE, .003, pos=(0, y + .0675, -.045 + q * .070), solid=False, fine=True); m.box((.014, .135, .126), c, STONE, .003, pos=(q * (b / 2 - .007), y + .0675, -.045), solid=False, fine=True)
        m.box((b + .014, .018, .012), c * 1.05, STONE, .003, pos=(0, y + .124, .032), solid=False, fine=True)
        m.grid(lambda u, v: np.stack([(u - .5) * (b - .02), y + .108 + .012 * noise(np.stack([u * 9, v * 3, 0 * u + b], -1)), -.045 - (v - .5) * .13], -1), 10, 2, '#4f4030', PLAIN, **O); pr.point_out(m, m.point((0, y - 5, 0)))
        for x in np.linspace(-b / 2 + .08, b / 2 - .08, 5): stalks(x + rng.normal(0, .02), -.045, .30, int(rng.integers(1, 4)))
        return [(x, y + .13, .034) for x in np.linspace(-b * .4, b * .4, 6)]
    k = int(rng.integers(1, 4)); X = np.linspace(-.28, .28, 3)[rng.permutation(3)[:k]] * (w / .8)
    for x in X:
        s = rng.uniform(.85, 1.15); c = tint(CLAY, rng, .8, 1.15)
        with m.at((x, y, -.045), yaw=rng.uniform(0, 90)): m.lathe([(0, .006), (.044 * s, .006), (.046 * s, 0), (.050 * s, 0), (.066 * s, .100 * s), (.074 * s, .101 * s), (.077 * s, .134 * s), (.069 * s, .136 * s), (.064 * s, .112 * s)], c, STONE, 18, solid=False); m.lathe([(.066 * s, .106 * s), (0, .112 * s)], '#4f4030', PLAIN, 14, solid=False)
        stalks(x, -.045, .34, int(rng.integers(2, 5)))
    return [(x, y + .13, .03) for x in X]


def vine(m, x0, x1, top, ground, rng, on):
    """An old grape, trained up by the corner and along over the door on a wire. Sixty years under water left the wood and took the leaves."""
    s = np.sign(x1 - x0); y0 = ground(x0, .24); W = curve([(x0 - s * .02, y0 - .08, .23), *([(x0 + s * .01, -.06, .205)] if y0 < -.12 else []), (x0 + s * .03, max(y0, -.10) + .5, .100), (x0 - s * .04, 1.25, .075), (x0 + s * .02, top - .45, .075), (x0 + s * .16, top - .10, .075), (x0 + s * .55, top + .01, .070)] + [(x, top + rng.normal(0, .018), .068) for x in np.arange(x0 + s * 1.05, x1, s * .55)], 4)
    far = np.r_[0, np.cumsum(np.linalg.norm(np.diff(W, axis=0), axis=1))]; u = far / far[-1]; T = norm(np.gradient(W, axis=0)); A = norm(np.cross(T, (0, 0, 1.))); c = rgb(VINE)
    for ph, r, k in ((0., .033, 1.), (2.5, .023, .8)):          # two stems that grew round each other
        a = far * 5.2 + ph; o = (A * np.cos(a)[:, None] + np.array([0, 0, 1.]) * np.sin(a)[:, None]) * (.025 * (1 - .6 * u))[:, None]; R = r * (1 - .72 * u) * (1 + .13 * np.sin(far * 23 + ph)); R[-1] = .002
        m.tube(W + o, R, lambda V: np.broadcast_to(c * k, V.shape) * (.75 + .5 * noise(V * 14)[..., None]), DEAD, 8, **O)
    m.tube([(x0 + s * .1, top - .030, .046), ((x0 + x1) / 2, top - .040, .046), (x1, top - .030, .046)], .0022, IRONB, METAL, 4, **O)
    for x in np.linspace(x0 + s * .12, x1, 5): rod(m, [(x, top - .030, -.02), (x, top - .030, .052)], .0045, IRONB, METAL, 5); pr.rust(m, x, top - .04, .0036, rng.uniform(.12, .4), .03, rng, on, '#8c5230', PLASTER)
    for q in np.arange(far[-1] * .30, far[-1], .17):          # spurs, each with its cane or two
        p = np.array([np.interp(q, far, W[:, i]) for i in range(3)]); d = 1 if rng.random() < .45 else -1
        for _ in range(int(rng.integers(1, 3))):
            l = rng.uniform(.10, .30) if d > 0 else rng.uniform(.16, .62); b = rng.normal(0, .35); e = [(0, 0, 0), (b * l * .3, d * l * .25, .035), (b * l * .7, d * l * .65, .055 + .03 * rng.random()), (b * l + rng.normal(0, .03), d * l, .04 + .05 * rng.random())]
            rod(m, [tuple(p + v) for v in e], np.linspace(.0062, .0018, 7), lambda V: np.broadcast_to(c * .9, V.shape) * (.75 + .5 * noise(V * 20)[..., None]), DEAD, 4, 2)
    return [tuple(p + (0, -.02, .02)) for p in W[len(W) // 3::3]]


def dress(m, side, L, H, n, sh, seed, ops, wins, dx, wall, ground, hang, ridge='x', inside=None, balcony=None, sign=None, ad=None, name=None):
    """One wall. ops, wins: its openings; dx: the middle of the door; ground(x, z): how high the street is there; hang(points, how many, how long, dice): weed."""
    on = rgb(wall); rng = np.random.default_rng(7000 + seed * 10 + side)
    if (side in (0, 2)) == (ridge == 'x') and seed not in DRY and not (ad and side == 2) and (side == 0 or rng.random() < .7 or ridge != 'x'): rainwater(m, L, H, seed if side in (0, 1) else -1, np.random.default_rng(7100 + seed * 10 + side), ground, on)
    shape = ('S', 'X', 'I', 'S')[seed % 4]
    if (side in (1, 3) or seed % 3 == 0 and seed not in VINES) and seed % 5 != 2 and not (ad and side == 2) and not (side == 0 and (name or balcony or sign)):
        for f in range(1, n):
            for x in (L * .22, L * .78): tie(m, x, f * sh + .40, shape, rng, on, f * sh + .055)
    for a, e, text, arrow in STREETS.get(seed, ()):
        if a == side: street(m, 1.22 if e == 0 else L - 1.22, sh + .235, text, rng, on, arrow)
    if side == 0:
        if seed in DATES and n > 1 and not name and not balcony and dx is not None: tablet(m, dx, sh + .44, DATES[seed], rng)
        if dx is not None:
            hw = .75; d = max(0, math.ceil((-ground(dx, .75) - .07 - .06) / .17)); hw += .12 * d
            if seed not in VINES: number(m, dx - .86, 2.44, NUMBER.get(seed, 1), rng, on)
            z = .11; q = 1 if seed % 2 else -1; bell(m, dx + q * .66, z, rng) if seed % 3 != 1 else None
            x = dx + q * (hw + .25)
            if .3 < x < L - .3: scraper(m, x, ground(x, .26), .26, rng)
            if not inside: slot(m, dx + .01, .98, -.308, rng) if seed % 4 != 3 else None; knocker(m, dx + .01, 1.50, -.310, rng) if seed % 3 == 1 or seed % 4 == 3 else None
        low = [a + w / 2 for a, b, w, h in wins if b < sh]
        for i, x in enumerate(low):
            if (seed + i) % 2 == 0 and ground(x, .1) < .10: vent(m, x, .32, .0905, rng)
        if seed in VINES and n > 1:
            s = VINES[seed]; x0 = .80 if s > 0 else L - .80; hang(vine(m, x0, L - 1.0 if s > 0 else 1.0, 2.655, ground, np.random.default_rng(7200 + seed), on), 34, (.12, .55), np.random.default_rng(7300 + seed))
    if not inside:
        for a, b, w, h in wins:
            if b > sh * .9 and h < 1.9 and rng.random() < (.33 if side == 0 else .14):
                with m.at((a + w / 2, 0, 0)): p = growing(m, w, b + .010, rng); hang(p, 16, (.10, .42), rng) if rng.random() < .7 else None
