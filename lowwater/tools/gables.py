"""What became of the walls that nobody meant to be looked at: windows walled up when there was a tax on them, or a bed to put there; and up in the gables
a round light to the loft, a dovecote, or a beam to hoist sacks by. In each wall's own frame, as in fronts.py, whose dice these don't touch."""
import math
import numpy as np
from kit import *
import props as pr
from props import IRONB, IRONL, TAU, rod, strap, tint

O = dict(solid=False); DARK, MORTAR = '#0d0b0a', '#8d7e6a'
BRICK, RUBBLE = ('#a8634a', '#b06a4c', '#98553f', '#b57a58'), ('#c2b091', '#a3967f', '#b59f7c', '#93866f')
UP = {1: 'light', 2: 'light', 3: 'dove', 4: 'hoist', 5: 'light', 6: 'dove', 7: 'light', 8: 'light', 9: 'hoist', 10: 'light', 12: 'dove', 13: 'light', 14: 'light', 20: 'light', 21: 'light', 22: 'hoist', 23: 'dove', 30: 'light',
      31: 'light', 32: 'dove', 33: 'light', 34: 'hoist', 35: 'light', 40: 'dove', 41: 'light', 43: 'light', 44: 'hoist', 45: 'dove', 46: 'light', 47: 'light', 50: 'hoist'}          # by whose house it is


def walled_up(m, x, y, w, h, rng, on):
    """A window that was: its stone frame, and in it brick or rubble laid by somebody in no hurry to be neat, limewashed over once and coming through."""
    ash = rng.random() < .35; H, L, tones = (.165, .30, RUBBLE) if ash else (.083, .245, BRICK); on = np.asarray(on)
    with m.at((x, y, 0)):
        m.box((w + .34, .12, .30), STN, STONE, pos=(0, -.05, .04), **O); m.box((w + .30, .20, .16), STN, STONE, pos=(0, h + .09, 0), **O)
        for s in (-1, 1): m.box((.13, h + .04, .13), STN, STONE, pos=(s * (w / 2 + .05), h / 2, 0), **O)
        m.quad((-w / 2, 0, .014), (w / 2, 0, .014), (w / 2, h, .014), (-w / 2, h, .014), MORTAR, STONE, (0, 0, 1), **O)
        n = round(h / H); H = h / n; a0, q = rng.uniform(0, TAU), rng.uniform(.35, .75); hole = (int(rng.integers(n // 2, n)), int(rng.integers(1, 3)))
        for i in range(n):
            xs = np.arange(-w / 2 + (i % 2 - 1) * L / 2, w / 2 + L, L); xs = np.unique(np.clip(xs + rng.normal(0, .006, len(xs)) * (np.abs(xs) < w / 2), -w / 2, w / 2))
            for j, (a, b) in enumerate(zip(xs, xs[1:])):
                if b - a < .03: continue
                if (i, j) == hole: m.quad((a, i * H, .0155), (b, i * H, .0155), (b, (i + 1) * H, .0155), (a, (i + 1) * H, .0155), '#1a1613', PLAIN, (0, 0, 1), **O); continue          # and one has dropped out
                d = rng.uniform(.012, .026); c = tint(rng.choice(tones), rng, .66, .98); up = (i + .5) / n; k = np.clip((up - q + .22 * math.sin(a * 5 + a0) + rng.normal(0, .20)) * 2.2, 0, 1); c = c + (on * .92 - c) * k * .8
                m.box((b - a - .010, H - .010, d), c, STONE, .003, pos=((a + b) / 2, (i + .5) * H, .014 + d / 2), **O)
        for _ in range(3): pr.rust(m, rng.uniform(-w / 2, w / 2), -.115, .0040, rng.uniform(.3, .8), rng.uniform(.05, .12), rng, on, '#6f6a58', PLASTER)          # where the sill drips


def ring(m, r, t, z, n, rng, c=STN):
    for q in (0, 180):
        with m.at((0, 0, 0), roll=q): pr.arch(m, 0, 0, r, r, n, t, -.01, z, c, None, rng, lap=.012)


def light(m, x, y, rng):
    """A round hole with louvres, so that the loft could breathe and the swallows couldn't get in."""
    r = .25
    with m.at((x, y, 0)):
        ring(m, r, .15, .075, 5, rng)
        a = np.linspace(0, TAU, 21)[:-1]; p = np.stack([r * np.cos(a), r * np.sin(a), 0 * a + .015], 1); m.tris(np.stack([p * (0, 0, 1), p, np.roll(p, -1, 0)], 1), np.tile((0., 0., 1.), (20, 3, 1)), DARK, PLAIN, **O)
        gone = int(rng.integers(9))
        for i in range(5):
            v = (i - 2) * .092; hw = math.sqrt(max(r * r - v * v, 0)) - .004
            if i != gone and hw > .05:
                with m.at((0, v, .033), pitch=38, roll=rng.normal(0, 1.2)): m.box((2 * hw, .078, .012), tint('#8a7a63', rng, .8, 1.05), WOOD, .003, **O)


def doves(m, x, y, rng):
    """Six front doors, each with somewhere to land."""
    for row, (k, dy) in enumerate(((3, 0), (2, .40), (1, .80))):
        W = k * .36 + .10; m.box((W, .045, .10), STN2, STONE, .010, pos=(x, y + dy - .024, .030), fine=True, **O)
        for i in range(k):
            with m.at((x + (i - (k - 1) / 2) * .36, y + dy, 0)):
                r, s = .068, .115; a = np.linspace(0, math.pi, 9); p = np.concatenate([[(-r, 0)], np.stack([-r * np.cos(a), s + r * np.sin(a)], 1), [(r, 0)]]); p = np.c_[p, np.full(len(p), .013)]; c = np.array((0, .08, .013))
                m.tris([[c, p[j + 1], p[j]] for j in range(len(p) - 1)] + [[c, p[0], p[-1]]], np.tile((0., 0., 1.), (len(p), 3, 1)), DARK, PLAIN, **O)
                pr.arch(m, 0, s, r, r, 5, .050, -.01, .030, STN, None, rng, b=.006)
                for q in (-1, 1): m.box((.054, s, .040), tint(STN, rng, .9, 1.06), STONE, .006, pos=(q * (r + .021), s / 2, .010), fine=True, **O)


def hoist(m, x, y, top, rng, on, out=.92):
    """A hatch into the loft, and above it the beam that whatever went in there came up by."""
    w, h = .84, 1.08; c = tint(rng.choice(('#7d6a50', '#6b7d68', '#7a5146')), rng); j = len(m.P)
    with m.at((x, y, 0)):
        m.quad((-w / 2, 0, .013), (w / 2, 0, .013), (w / 2, h, .013), (-w / 2, h, .013), DARK, PLAIN, (0, 0, 1), **O); m.box((w + .30, .10, .24), STN2, STONE, .02, pos=(0, -.05, .06), **O)
        for s in (-1, 1): m.box((.10, h + .02, .11), tint(WOODD, rng), WOOD, .012, pos=(s * (w / 2 + .045), h / 2, .03), **O)
        m.box((w + .36, .13, .13), tint(WOODD, rng), WOOD, .014, pos=(0, h + .065, .035), **O)
        for i in range(5):
            b = w / 5; m.box((b - .007, h - .02 - .02 * rng.random(), .026), tint(c, rng, .86, 1.08), PAINT, .004, pos=((i - 2) * b, h / 2, .030), fine=True, **O)
        for v in (.22, .84):
            strap(m, [(-w / 2 + .01, v, .0475), (w / 2 - .10, v, .0475)], .042, (0, 1, 0), IRONB, .007, METAL); [pr.nail(m, (q * w, v, .0505), 2, 1, .010) for q in (-.42, -.12, .20)]
            pr.rust(m, w * .30, v - .02, .0446, rng.uniform(.12, .3), .05, rng, c, '#7c4a2c')
        rod(m, [(w / 2 - .16, .52, .046), (w / 2 - .16, .53, .085), (w / 2 - .16, .65, .085), (w / 2 - .16, .66, .046)], .008, IRONB, METAL, 6)
    with m.at((x, top, 0)):
        pr.beam(m, (0, 0, -.05), (0, 0, out), .15, .18, WOODD, rng, .014, .03); s = min(.62, top - y - h - .26); rod(m, [(0, -s, .008), (0, .02 - s, .06), (0, -.13, .52), (0, -.092, .56)], .019, IRONB, METAL, 7)          # a stay under it
        z = out - .12; strap(m, [(-.079, -.21, z), (-.079, .094, z), (.079, .094, z), (.079, -.21, z)], .050, (0, 0, 1), IRONB, .007, METAL)
        with m.at((0, -.17, z), roll=90): m.lathe([(0, -.026), (.080, -.026), (.080, -.018), (.062, -.010), (.062, .010), (.080, .018), (.080, .026), (0, .026)], tint('#6d5a44', rng), WOOD, 18, **O)          # the wheel, across the beam
        m.tube([(-.092, -.17, z), (.092, -.17, z)], .010, IRONL, METAL, 7, **O)
        d = rng.uniform(.5, .8); q = np.linspace(0, 1, 9); m.tube(np.stack([.004 * np.sin(q * 9), -.17 - d * q, z + .070 + 0 * q], 1), .011, '#8d7d5e', LAID, 7, **O); m.tube([(0, -.17, z + .070), (0, -.105, z + .040), (0, -.098, z), (0, -.105, z - .040), (0, -.17, z - .070), (0, -.29, z - .068)], .011, '#8d7d5e', LAID, 7, **O)
        rod(m, [(.004, -.17 - d + .02, z + .070), (.0, -.20 - d, z + .072), (.0, -.27 - d, z + .10), (0, -.31 - d, z + .07), (0, -.27 - d, z + .035)], .009, IRONB, METAL, 6)
        pr.rust(m, .03, -s - .01, .0040, min(.7, top - y - h - .14 - s), .05, rng, on, '#8a5a38', PLASTER)


def dress(m, side, L, H, n, sh, seed, ops, xs, got, ridge, back, inside, ad, wall):
    """got: where the plaster has come away, and how far."""
    on, rng = rgb(wall), np.random.default_rng(7400 + seed * 10 + side)
    if side and (side != 2 or back and not ad):
        for f in range(n):
            for q in xs:
                w, h, y = (.95, 1.35, f * sh + .95) if f < n - 1 or n == 1 else (.8, 1.05, f * sh + 1.)
                if inside == 'blue' and side == 3 and f == 1: q = L - q
                if any(abs((o[0] + o[2]) / 2 - q) < 1.4 and o[1] < y + h + .3 and o[3] > y - .3 for o in ops) or any(abs(a - q) < w / 2 + A + .15 and abs(b - y - h / 2) < h / 2 + B + .15 for a, b, A, B in got) or rng.random() < .3: continue
                walled_up(m, q, y, w, h, rng, on)
    if (side in (1, 3)) == (ridge == 'x'):
        what = UP.get(seed) if side in (0, 1 if seed % 2 else 3) else 'light' if seed % 3 else None; rise = L / 2 * math.tan(math.radians(31))
        if what == 'light': light(m, L / 2, H + rise * .36, rng)
        elif what == 'dove':
            with m.at((L / 2, H + rise * .16, 0), scale=1.45): doves(m, 0, 0, rng)
        elif what == 'hoist': hoist(m, L / 2, H + .06, H + rise - .42, rng, on)
