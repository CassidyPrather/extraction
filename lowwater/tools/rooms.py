"""What the people put there: the tools of each trade on the walls of the five houses you can go into, and what a family leaves.
A thing for a wall has its origin on the plaster, z = 0, and faces +z; a thing for a floor stands on y = 0 with the wall behind it.
Each has dice of its own, so nothing here moves anything in the town."""
import math
import numpy as np
from kit import *
import props as pr
from props import IRONB, IRONL, BRASS, ROPE, PINE, OAK, WALNUT, TAU, C, Sn, beam, curve, loop, mix, nail, plank, rod, sawn, skin, strap, stroke, tint, turned, lettered, written, own, wet

O = dict(solid=False)
RADDLE, ASH, INKY = '#a23c28', '#c9a878', '#33302c'
def say(c): return lambda V: np.ones(V.shape) * (rgb(c) if isinstance(c, str) else c)
def R_(n): return np.random.default_rng(n)

def hook(m, x, y, out=.050, up=.022, r=.0042, c=IRONB, z=-.004):
    """A smith's hook driven into the wall; things hang at (x, y + r, out)."""
    pr.rod(m, [(x, y, z), (x, y, out * .75), (x, y + up * .3, out + .006), (x, y + up, out + .007)], r, c, METAL, 6, 2)

def disc(m, x, y, r, z, c, n=8, kind=PLAIN, squash=1.0):
    a = np.linspace(0, TAU, n + 1); p = np.stack([x + r * np.cos(a), y + r * squash * np.sin(a), a * 0 + z], 1); m.tris([[(x, y, z), p[i], p[i + 1]] for i in range(n)], np.tile((0., 0., 1.), (n, 3, 1)), c, kind, **O)

def words(m, text, x, y, h, color, z, gap=.13, wide=1.0, thick=1.0):
    """props.lettered, for signs a hand high or less: the same capitals in half the triangles."""
    L, at = [], 0.
    for ch in text:
        if ch == ' ': at += .36; continue
        s, w = pr.capital(ch); L += [np.asarray(q, float) * (wide, 1) + (at * wide, 0) for q in s]; at += w + gap
    at -= gap; V = []
    for q in L:
        if len(q) > 6 and h < .07: q = q[np.unique(np.r_[0:len(q):2 if len(q) < 20 else 3, len(q) - 1])]
        d = np.gradient(q, axis=0); d /= np.linalg.norm(d, axis=1, keepdims=True) + 1e-9; s = np.column_stack([-d[:, 1], d[:, 0]]); hw = np.hypot(s[:, 0] * .078, s[:, 1] * .056)[:, None] * thick; A, B = q + s * hw, q - s * hw; V += [np.stack([A[:-1], B[:-1], B[1:]], 1), np.stack([A[:-1], B[1:], A[1:]], 1)]
    V = np.concatenate(V); V[..., 1] = np.clip(V[..., 1], -.12 if ',' in text else 0, 1); V = np.concatenate([(V - (at * wide / 2, 0)) * h + (x, y), np.full((*V.shape[:2], 1), z)], -1); a = np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0])[:, 2]; V[a < 0] = V[a < 0][:, ::-1]; V = V[np.abs(a) > 1e-8]; m.tris(V, np.tile((0., 0., 1.), (len(V), 3, 1)), color(V) if callable(color) else color, PLAIN, **O)

def flatcut(m, E, th, color, kind=WOOD, z=0.0, back=False):
    """A thin thing cut to outline E (anticlockwise), its back at z, that nobody will see behind."""
    E = np.asarray(E, float); n = len(E); F = np.array(pr.ears([tuple(q) for q in E])); on = lambda q, h: np.concatenate([q, np.full((*q.shape[:-1], 1), h)], -1); P, N = [on(F, z + th)], [np.tile((0., 0., 1.), (len(F), 3, 1))]
    if back: P.append(on(F[:, ::-1], z)); N.append(np.tile((0., 0., -1.), (len(F), 3, 1)))
    A, B = E, np.roll(E, -1, 0); d = norm(B - A); nn = np.column_stack([d[:, 1], -d[:, 0], d[:, 0] * 0]); a, b, c, e = on(A, z), on(B, z), on(B, z + th), on(A, z + th); P += [np.stack([a, b, c], 1), np.stack([a, c, e], 1)]; N += [np.repeat(nn[:, None], 3, 1)] * 2
    m.tris(np.concatenate(P), np.concatenate(N), color, kind, **O)

def sheet(m, w, h, c, r, curl=.012, z=.006, nu=5, nv=5, lift=(1, -1), y=0.0):
    """Paper that has been wet and dried again, its top edge at y: it cockles, and one corner comes away."""
    s = r.uniform(0, 40)
    def f(u, v): x, q = (u - .5) * w, -v * h; cx = np.clip((u - .5) * 2 * lift[0], 0, 1); cy = np.clip(v if lift[1] < 0 else 1 - v, 0, 1); return np.stack([x, y + q, z + .0035 * (noise(np.stack([u * 3 + s, v * 3, u * 0], -1)) - .3) * np.minimum(v * 4, 1) + curl * cx ** 2 * cy ** 2], -1)
    m.grid(f, nu, nv, lambda V: rgb(c) * (.86 + .22 * fbm(V * 11 + s, 2) - .14 * np.clip((y - V[..., 1]) / h - .62, 0, 1))[..., None], CLOTH, True, **O); return f


# ---------------------------------------------------------------- the mill ---
def bills(m, r):
    """What a miller dressed his stones with. Steel bills, sharpened at both ends, tucked under a strap; two of the ash thrifts that hold one while you work, hung by their heads; and the staff, rubbed with raddle and laid on the stone to find where it stands proud."""
    j = len(m.P); W = 1.24; plank(m, (W, .150, .026), OAK, (0, 0, .013), r, .006, .3, nails=((-.93, .5), (-.93, -.5), (.93, .5), (.93, -.5)), **O); m.refine(j, lambda k: .62)
    X = [-.52, -.425, -.33, -.235, -.14, -.045]; z = .026
    for i, x in enumerate(X):
        if i == 4: m.quad((x - .021, -.105 + .032, z + .0030), (x + .021, -.105 + .032, z + .0030), (x + .020, .073, z + .0030), (x - .020, .073, z + .0030), '#5b3a22', PLAIN, (0, 0, 1), **O); continue          # one never came back; it left its rust on the board
        dy, w, L = r.uniform(-.018, .018), .0205, .118 - (.022 if i == 1 else 0); T = [(-L, .020, .0008), (-L * .80, .021, .0045), (-.032, .0175, .0085), (.032, .0175, .0085), (L * .80, .021, .0045), (L, .020, .0008)]; j1 = len(m.P)
        with m.at((x, dy, z + .0095), roll=r.normal(0, 2.4)):
            V = [np.array([(sx * a, q, sz * t) for sx, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]) for q, a, t in T]; skin(m, [v[::-1] for v in V], '#6d7072', METAL, 25)
            for s in (-1, 1): m.quad(*[(sx * .0195, s * q, .0005 + zz) for sx, q, zz in ((-1, L * .84, .0045), (1, L * .84, .0045), (1, L * .985, .0022), (-1, L * .985, .0022))], '#a9adad', METAL, (0, s * .1, 1), **O)
        pr.rusty(m, j1, .20 + .25 * (i % 3 == 1), 34)
    xs = [-.572]; [xs.extend((x, x + .0475)) for x in X]; P = [(-.595, .004, z + .003)]          # the strap goes over each and is nailed down between
    for x in X: h = .0215 if x != X[4] else .0095; P += [(x - .029, .004, z + .003), (x - .0185, .004, z + h), (x + .0185, .004, z + h), (x + .029, .004, z + .003)]
    strap(m, P, .030, (0, 1, 0), '#5a3a26', .0030, CLOTH, 1); [disc(m, x, .004, .0052, z + .0062, BRASS, 6, METAL) for x in (-.572, *[x + .0475 for x in X[:-1]], X[-1] + .040)]
    for i, (x, L) in enumerate(((.20, .37), (.42, .345))):       # the thrifts
        for s in (-1, 1): m.tube([(x + s * .0310, -.028, z - .006), (x + s * .0310, -.022, .118)], [.0085, .0070], WOODL, WOOD, 7, **O)
        with m.at((x, -.019, .076), roll=(1.6, -2.2)[i], yaw=(5, -7)[i]):
            turned(m, [(0, .118), (.030, .114), (.0385, .100), (.041, .060), (.0385, .018), (.029, .002), (.0165, -.022), (.0150, -.060), (.0170, -.150), (.0200, -.230), (.0185, -L + .035), (.0205, -L + .012), (.016, -L), (0, -L)], ('#b98f5c', '#a87c4b')[i], 9, **O); m.lathe([(.0418, .046), (.0428, .048), (.0428, .072), (.0418, .074)], '#8a6a42', WOOD, 11, **O) if i else None
            j1 = len(m.P)
            if i == 0:                                       # a bill left in it, wedged with leather
                for s in (-1, 1):
                    a = [(s * .030, .0145, .0085), (s * .085, .0170, .0070), (s * .112, .0200, .0010)]; V = [np.array([(q, .060 + sy * h, sz * t) for sy, sz in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]) for q, h, t in a]; skin(m, V if s < 0 else [v[::-1] for v in V], '#74787a', METAL, 25); m.box((.012, .036, .023), '#4a3020', CLOTH, .003, pos=(s * .041, .060, 0), fine=True, **O)
            else: m.quad((.0385, .046, .0090), (.0385, .046, -.0090), (.0385, .074, -.0090), (.0385, .074, .0090), '#1c130c', PLAIN, (1, 0, 0), **O)
            pr.rusty(m, j1, .25, 34)
    # the staff, on two brackets
    y = -.565
    for x in (-.47, .43): m.box((.034, .085, .020), OAK, WOOD, .004, pos=(x, y - .030, .010), fine=True, **O); m.box((.034, .022, .095), OAK, WOOD, .004, pos=(x, y - .011, .0555), fine=True, **O); m.box((.034, .036, .012), OAK, WOOD, .003, pos=(x, y + .014, .098), fine=True, **O); nail(m, (x, y - .052, .020), 2, 1, .0055)
    with m.at((-.01, y + .0375, .050), roll=.0, yaw=.6):
        m.box((1.18, .075, .058), '#b58a58', WOOD, .004, fine=True, **O); c = rgb('#b58a58')
        m.grid(lambda u, v: np.stack([(u - .5) * 1.166, .0400 + 0 * u, (.5 - v) * .046], -1), 14, 2, lambda V: mix(c * .8, RADDLE, np.clip(4.5 * (fbm(V * (9, 1, 34) + 4, 3) - .40), 0, 1)[..., None]), PLAIN, **O); m.grid(lambda u, v: np.stack([(u - .5) * 1.166, -.006 + v * .040, .0325 + 0 * u], -1), 14, 2, lambda V: mix(c * .7, RADDLE, (np.clip(4.5 * (fbm(V * (12, 26, 1) + 9, 3) - .44), 0, .95) * np.clip((V[..., 1] + .012) / .04, 0, 1))[..., None]), PLAIN, **O)
        m.tube([(-.555, -.0378, .0), (-.555, -.075, .012), (-.560, -.135, .010)], .0022, ROPE, LAID, 4, **O)
    # and a goose's wing to sweep the meal up with
    hook(m, .560, .010, .046, .020, .0036, z=.022); m.tube([(.560, .0125, .046), (.566, -.020, .043), (.560, -.034, .040), (.554, -.020, .043), (.560, .0125, .046)], .0020, ROPE, LAID, 4, **O)
    with m.at((.560, -.040, .038), roll=-4):
        m.tube([(0, .010, 0), (.002, -.030, .002), (.006, -.085, 0)], [.0125, .0135, .0080], '#d9d0ba', CLOTH, 7, **O); [m.tube(loop(.0142, 7, 'xz', (0, -.004 - k * .0052, .001)), .0026, '#8a6b3f', CLOTH, 3, **O) for k in range(2)]
        for k in range(11):
            t = k / 10; a = math.radians(-24 + 40 * t); L = .300 - .120 * t ** 1.5; o = np.array([.004 + .004 * t, -.045 - .02 * (1 - t), .012 - .0022 * k]); d = np.array([Sn(a), -C(a), 0]); s = np.array([C(a), Sn(a), .10]); w = .019 - .003 * t; q = np.linspace(0, 1, 5); bow = .035 * (1 - t)
            mid = o + d * (q * L)[:, None] + np.array([-1., 0, 0]) * (bow * q ** 2)[:, None]; W_ = w * np.array([.25, .8, 1, .85, .16]); c = tint(('#e4dcc8', '#d3c9b3', '#c4b9a2')[k % 3], r, .94, 1.05)
            m.grid(lambda u, v: mid[np.round(u * 4).astype(int)] + s * ((v - .5) * 2 * W_[np.round(u * 4).astype(int)])[..., None], 4, 1, lambda V: c * (1 - .30 * np.clip((-.20 - V[..., 1:2]) / .15, 0, 1)), CLOTH, True, **O); m.tube(mid[[0, 4]] + (0, 0, .0008), [.0016, .0006], '#f0e9d6', CLOTH, 3, **O)
    pr.weather(m, j, .22)


def burr(m, r, R=.47, th=.125):
    """A stone worn too thin to grind with, stood against the wall with its face out, so you see what the bills were for: eight harps of furrows, each cut steep on one side and running up to nothing on the other."""
    j = len(m.P); L = -math.degrees(math.asin(.155 / (2 * R)))
    with m.at((0, .010, .285), pitch=L), m.at((0, R, 0)):
        eye, k = .088, 8; w, d = .030, .0085; T = []
        ang = np.linspace(0, TAU / k, 4); rad = np.array([eye, .23, R - .010]); P = lambda i, q: (rad[i] * C(ang[q]), rad[i] * Sn(ang[q]))
        for i in range(2):
            for q in range(3): a, b, c, e = P(i, q), P(i + 1, q), P(i + 1, q + 1), P(i, q + 1); T += [[a, b, c], [a, c, e]]
        T0 = np.array(T); cuts = [.004, .100, .185, .262]          # how far each furrow lies from the harp's first edge, parallel to it
        for y0 in cuts:
            for off in (0, .0015, w): T0 = pr.carve(T0, lambda q: q[..., 1] - (y0 + off))
        mid = T0.mean(1); foot = np.zeros(len(T0)) - 1
        for i, y0 in enumerate(cuts): foot[(mid[:, 1] > y0) & (mid[:, 1] < y0 + w)] = i
        def deep(q, f): y = q[..., 1] - np.array([*cuts, 0])[f.astype(int)][:, None]; return np.where(f[:, None] < 0, 0, np.where(y < .0015, y / .0015, (w - y) / (w - .0015)) * -d)
        Z = np.concatenate([T0, deep(T0, foot)[..., None]], -1); pal = [tint(q, r, .92, 1.05) for q in ('#c9bda0', '#b9ab8d', '#d0c2a2', '#b3a184', '#c2b49a')]
        for h in range(k):
            a = -h * TAU / k; M = np.array([[C(a), -Sn(a), 0], [Sn(a), C(a), 0], [0, 0, 1]]); V = Z @ M.T; N = norm(np.cross(V[:, 1] - V[:, 0], V[:, 2] - V[:, 0])); N *= np.sign(N[:, 2:]); c = V.mean(1); rr = np.hypot(c[:, 0], c[:, 1]); th_ = (np.arctan2(c[:, 1], c[:, 0]) + .35) % TAU
            blk = np.where(rr < .25, (th_ / TAU * 5).astype(int), 5 + (th_ / TAU * 9 + .4).astype(int)); col = np.array(pal)[(blk * 7 + 3) % 5][:, None] * (.86 + .22 * fbm(V * 23, 2))[..., None]
            red = np.clip(3.0 * (fbm(V * 7 + 3, 3) - .52), 0, .62)[..., None] * (foot < 0)[:, None, None]; col = col * (1 - red) + rgb(RADDLE) * red; col = np.where((foot >= 0)[:, None, None], col * .62, col); m.tris(V, np.repeat(N[:, None], 3, 1), col, STONE, **O)
        with m.at((0, 0, -th), pitch=90): m.lathe([(0, 0), (R - .02, 0), (R, .015), (R + .002, th - .012), (R - .010, th)], tint(STN2, r, .84, .92), STONE, 24, arc=359.99, **O); m.lathe([(eye, th), (eye, .0)], '#6b6150', STONE, 20, flip=False, **O); m.lathe([(R + .001, .030), (R + .009, .033), (R + .009, .072), (R + .001, .075)], IRONB, METAL, 24, arc=359.99, **O)
        with m.at((0, 0, -th), pitch=90): m.lathe([(0, .012), (eye + .004, .012)], '#2a241c', PLAIN, 14, flip=False, **O)
        for s in (-1, 1): m.box((.060, .030, .030), '#5a5140', STONE, .004, pos=(s * (eye + .012), 0, -.0165), fine=True, **O)          # where the rynd was let in
        m.box((2 * R * .92, 2 * R * .92, th), STN2, STONE, 0, pos=(0, 0, -th / 2)); pr.drop(m, .02)
    for x, a in ((-.17, 8), (.20, -11)):                        # chocked, so it can't walk
        with m.at((x, 0, .292), yaw=a): sawn_wedge(m, .13, .055, .062, tint(WOODL, r, .75, .95))
    pr.rusty(m, j, .35, 22)


def sawn_wedge(m, L, h, w, c):
    """A wedge along z, its thin end towards the wall."""
    P = [(-w / 2, 0, L / 2), (w / 2, 0, L / 2), (w / 2, 0, -L / 2), (-w / 2, 0, -L / 2), (-w / 2, h, L / 2), (w / 2, h, L / 2)]; T, N = [], []
    for q, n in (((0, 1, 5, 4), (0, 0, 1)), ((4, 5, 2, 3), (0, L, h)), ((1, 2, 5), (1, 0, 0)), ((3, 0, 4), (-1, 0, 0))):
        for a in range(1, len(q) - 1): T.append([P[q[0]], P[q[a]], P[q[a + 1]]]); N.append([n] * 3)
    m.tris(T, N, c, WOOD, **O)


def bail(m, r, R=.40):
    """The irons that lift the runner off its bed: a half hoop, a pin through each end that goes into the stone's side, and an eye to put the crane's hook in."""
    j = len(m.P); a = np.radians(np.linspace(-8, 188, 23)); y0 = -R - .062
    strap(m, np.stack([R * np.cos(a), y0 + R * np.sin(a), a * 0 + .044], 1), [.034, *[.040] * 7, .050, .058, .062, .066, .062, .058, .050, *[.040] * 7, .034], (0, 0, 1), IRONB, .016, METAL, 1)
    for s in (-1, 1):
        e = np.array([s * R * C(math.radians(8)), y0 - R * Sn(math.radians(8)), .044])
        with m.at(tuple(e), roll=s * 8): m.box((.024, .080, .060), IRONB, METAL, .006, pos=(0, -.020, 0), fine=True, **O)
        m.tube([e + (s * .060, -.020, 0), e + (s * .030, -.020, 0), e + (-s * .075, -.022, 0), e + (-s * .085, -.022, 0)], [.021, .021, .0145, .009], IRONL, METAL, 10, **O); m.tube(loop(.020, 9, 'yz', tuple(e + (s * .064, -.042, 0))), .0034, IRONL, METAL, 4, **O)
    m.lathe([(.016, -.030), (.024, -.024), (.024, .006), (.012, .012), (.012, .030)], IRONL, METAL, 9, **O); R0, t0 = m.stack[-1]; m.P[-1] = m.P[-1] + R0 @ np.array((0, -.052, .044))
    m.tube(loop(.030, 13, 'xy', (0, .004, .044)), .0085, IRONL, METAL, 6, **O); m.tube([(0, .026, -.02), (0, .027, .055), (0, .030, .070), (0, .052, .076)], [.0105, .0095, .0085, .0060], IRONB, METAL, 7, **O); pr.rusty(m, j, .45, 20)


def ark(m, r, W=1.30, D=.56, H=.86):
    """The meal ark: riven oak let into posts, a lid for each half. One has been left up against the wall. What was in there is a grey cake now."""
    j = len(m.P); c = lambda: tint('#9a7044', r, .84, 1.08); zf = D; hb = H + .10; t = .026
    for x in (-W / 2 + .035, W / 2 - .035):
        for z, h in ((.050, hb), (zf - .035, H)): m.box((.070, h, .070), c(), WOOD, .009, pos=(x, h / 2, z), fine=True, **O)
        for i in range(3): plank(m, (.020, .205, D - .13), '#8f6840', (x, .145 + .105 + i * .213, D / 2), r, .004, .15, **O)
        P = [(x, .784, .085), (x, .784, zf - .07), (x, H - .004, zf - .07), (x, hb - .012, .085)]
        for s in (-1, 1): m.quad(*[np.array(q) + (s * .010, 0, 0) for q in P], '#8f6840', WOOD, (s, 0, 0), **O)
    for i in range(3): j1 = len(m.P); plank(m, (W - .13, .212, t), '#a2774a', (0, .145 + .108 + i * .2165, zf - .033), r, .006, .12, **O); m.refine(j1, lambda k: .60 if i else 9.); plank(m, (W - .13, .235, t), '#7d5a37', (0, .145 + .118 + i * .24, .040), r, .004, .1, **O) if i == 2 else m.box((W - .13, .235, t), '#7d5a37', WOOD, 0, pos=(0, .263 + i * .24, .040), **O)
    m.box((W - .13, .060, .032), c(), WOOD, .005, pos=(0, H - .034, zf - .033), fine=True, **O); m.box((W - .12, .070, .034), c(), WOOD, .006, pos=(0, .110, zf - .030), fine=True, **O); m.box((.024, .66, D - .12), '#8a6540', WOOD, .004, pos=(0, .47, D / 2), fine=True, **O)
    m.quad((-W / 2 + .05, .152, .05), (-W / 2 + .05, .152, zf - .05), (W / 2 - .05, .152, zf - .05), (W / 2 - .05, .152, .05), '#6b4f33', WOOD, (0, 1, 0), **O)
    for i, y in enumerate((.2535, .47)): [nail(m, (s * (W / 2 - .035), y + q, zf), 2, 1, .0075, IRONB) for s in (-1, 1) for q in ((-.05,) if i else (.05,))]
    ink = lambda V: mix('#a2774a', '#1d1916', (.97 - .45 * np.clip(noise(V * 45) * 2.2 - 1.0, 0, 1))[..., None]); z = zf - .033 + t / 2 + .0018
    for x, s in ((-W / 4 + .01, 'OATS'), (W / 4 - .01, 'MEAL')): words(m, s, x, .505, .085, ink, z, .16, 1.1)
    for x0, x1 in ((.02, W / 2 - .06),): pr.silt(m, x0, .062, x1, zf - .055, r, .10, 'rb', 8, -.30, c='#a89c82', y=.40); m.box((x1 - x0, .25, D - .14), '#6e6452', PLAIN, 0, pos=((x0 + x1) / 2, .277, D / 2), **O)
    ang = math.degrees(math.atan2(hb - H, D - .06))
    for k, x in enumerate((-W / 4 - .004, W / 4 + .004)):       # the lids: two boards and two battens, on strap hinges
        with m.at((x, hb + .004, .046), pitch=ang if k == 0 else -84):
            w = W / 2 + .012; L = D + .030
            for q in range(2): plank(m, (w, .022, L / 2 - .003), '#a67d50', (0, .012, L * (.25 + .5 * q)), r, .005, .15, **O)
            for s in (-1, 1): m.box((.055, .018, L - .11), c(), WOOD, .004, pos=(s * (w / 2 - .10), (-.0065 if k else .0325), L / 2 + (.0 if k else .01)), fine=True, **O)
            if k == 0: m.box((.12, .030, .026), c(), WOOD, .006, pos=(0, .037, L - .045), fine=True, **O)
        for s in (-1, 1): m.tube([(x + s * .20 - .03, hb + .004, .041), (x + s * .20 + .03, hb + .004, .041)], .0085, IRONB, METAL, 7, **O)
    with m.at((.36, .492, .285), yaw=128, pitch=10):             # and the scoop: one piece of sycamore, hollowed
        f = lambda q: lambda u, v: (lambda a, z, k: np.stack([k * np.cos(a), .050 - k * .95 * np.sin(a) * np.where(z > .10, 1 - (z - .10) * 3.4, 1), z], -1))(np.pi * (u * 1.0), v * .20, (.062 - q) * np.interp(v, [0, .06, 1], [.86, 1, .94]))
        m.grid(lambda u, v: f(0)(1 - u, v), 10, 4, '#a98a5f', WOOD, **O); m.grid(f(.006), 10, 4, '#cdae80', WOOD, **O); m.lathe([(0, 0), (.055, 0), (.055, .010), (0, .010)], '#b79565', WOOD, 14, arc=180, **O); q = m.P[-1]; R0, t0 = m.stack[-1]; s_ = pr.local(m, -1); m.P[-1] = (np.stack([s_[..., 0], .050 - s_[..., 2] * .95, s_[..., 1]], -1)) @ R0.T + t0; n_ = m.N[-1] @ R0; m.N[-1] = np.stack([n_[..., 0], -n_[..., 2], n_[..., 1]], -1) @ R0.T
        m.tube([(0, .024, .004), (0, .030, -.030), (0, .036, -.085), (0, .040, -.120), (0, .041, -.128)], [.012, .0105, .0125, .0140, .006], '#b79565', WOOD, 9, **O)
    m.box((W, .80, D), OAK, WOOD, 0, pos=(0, .40, D / 2)); pr.drop(m, .03); pr.weather(m, j, .34)


def truck(m, r):
    """The sack truck: two ash shafts, a plate to get under a sack, a pair of little iron wheels that turned a groove in the floor."""
    j = len(m.P); ax = (.088, -.062); lean = -9.0          # the axle, and how it stands back on its wheels
    with m.at((0, ax[0] + .001, .200), pitch=lean), m.at((0, -ax[0], -ax[1])):
        X = lambda y: .148 + .060 * y / 1.22; cc = tint('#a98353', r, .95, 1.05)
        for s in (-1, 1):
            beam(m, (s * X(.02), .020, 0), (s * X(1.06), 1.06, 0), .036, .048, cc, r, .007)
            m.tube(curve([(s * X(1.03), 1.03, 0), (s * X(1.10), 1.10, -.004), (s * X(1.18), 1.18, -.028), (s * X(1.25), 1.245, -.062)], 3), [.022, .022, .0215, .0185, .0170, .0170, .0180, .0200, .0205, .012], cc, WOOD, 8, **O); m.lathe([(.0245, 0), (.0265, .003), (.0265, .022), (.0245, .025)], IRONB, METAL, 11, **O); R0, t0 = m.stack[-1]; m.P[-1] = m.P[-1] + R0 @ np.array((s * X(1.045), 1.035, 0))
            strap(m, [(s * X(.30), .30, .0262), (s * X(.10), .10, .0262), (s * X(.02), .022, .0255), (s * X(.0), .004, .036), (s * X(0), .003, .10), (s * X(0), .003, .185)], .030, (1, 0, 0), IRONB, .0050, METAL, 1); [nail(m, (s * X(y), y, .0285), 2, 1, .0065, IRONL) for y in (.13, .27)]
            m.box((.020, .085, .062), IRONB, METAL, .004, pos=(s * (X(.09) - .002), ax[0] + .012, -.044), fine=True, **O)
        m.box((.365, .0065, .150), '#4b5054', METAL, .002, pos=(0, .0085, .112), fine=True, **O)
        for y, h in ((.225, .040), (.50, .038), (.78, .036)): w = X(y) - .008; m.grid(lambda u, v: np.stack([(u * 2 - 1) * w, y + (v - .5) * h, .010 - .030 * (1 - (u * 2 - 1) ** 2)], -1), 8, 1, tint('#a98353', r, .85, 1.0), WOOD, True, **O); m.grid(lambda u, v: np.stack([(u * 2 - 1) * w, y + h / 2 + 0 * u, .010 - v * .014 - .030 * (1 - (u * 2 - 1) ** 2)], -1), 8, 1, '#9a7648', WOOD, True, **O)          # hollowed to a sack's back
        m.tube([(-.215, *ax), (.215, *ax)], .0095, IRONL, METAL, 8, **O)
        for s in (-1, 1):
            with m.at((s * .194, *ax), roll=90):
                q = ax[0] - .0; m.lathe([(q - .016, -.017), (q, -.015), (q, .015), (q - .016, .017), (q - .016, -.017)], IRONB, METAL, 16, arc=359.99, **O); m.lathe([(0, -.024), (.021, -.024), (.021, .024), (0, .024)], IRONL, METAL, 8, **O)
                for k in range(5):
                    with m.at(yaw=k * 72 + 20 * s): m.box((q - .032, .010, .015), IRONB, METAL, 0, pos=((q + .004) / 2, 0, 0), **O)
        with m.at((0, .965, .029), roll=-4): m.tube(curve([(-X(.96) - .022, .0, .0), (-.06, -.060, .006), (.07, -.066, .008), (X(.96) + .022, .0, .0)], 4), .0050, ROPE, LAID, 5, **O)
        for s in (-1, 1): [m.tube([(s * X(.96) + .026 * C(a), .965 + k * .010 - s * .012, .031 * Sn(a)) for a in np.linspace(0, TAU, 9)], .0048, ROPE, LAID, 3, **O) for k in range(2)]
    pr.weather(m, j, .30); pr.rusty(m, j, .25, 24); m.box((.44, 1.1, .20), OAK, WOOD, 0, pos=(0, .55, .13)); pr.drop(m, .04)


def sieves(m, r):
    """Three sieves on three pegs, wide to fine: wire for chaff, horsehair for bran, silk for the flour the baker wanted. The hair one has gone through."""
    j = len(m.P)
    for x, y, R, H, how, ro in ((-.36, .0, .245, .105, 'wire', 5), (.135, .11, .195, .090, 'hair', -7), (.50, -.06, .145, .080, 'silk', 3)):
        m.tube([(x, y + .004, -.004), (x, y + .012, .10), (x, y + .015, .150)], [.0125, .0110, .0085], WOODL, WOOD, 7, **O); c = tint(ASH, r, .82, 1.0); n_ = {'wire': 26, 'hair': 22, 'silk': 18}[how]
        with m.at((x, y + .008 + .0105 - R + .006, .026), roll=ro), m.at(pitch=90):
            m.lathe([(R - .006, 0), (R, 0), (R, H), (R - .006, H)][1:], c, WOOD, n_, arc=359.99, **O); m.lathe([(R - .006, H), (R - .006, 0)], c * .8, WOOD, n_, arc=359.99, flip=False, **O); m.lathe([(R, .004), (R + .005, .004), (R + .005, .030), (R, .030)][1:], tint(ASH, r, .7, .85), WOOD, n_, arc=359.99, **O)
            for a in (-.10, .10):
                with m.at(yaw=math.degrees(a) + 20, pos=(0, 0, 0)): m.box((.006, H * .55, .030), c * .8, WOOD, .002, pos=(R + .003, H * .58, 0), **O) if a > 0 else None; [nail(m, (R + .006, H * q, (.0 if a < 0 else .010)), 0, 1, .0035, IRONL) for q in (.55,)] if a > 0 else None
        with m.at((x, y + .008 + .0105 - R + .006, .040), roll=ro + 45 * (how == 'silk')):
            k = R - .006
            if how == 'wire':
                n = 27; q = np.linspace(-1, 1, n + 2)[1:-1] * k; h = np.sqrt(k * k - q * q); w = .0011; P = []
                for a, b in zip(q, h): P += [[(a - w, -b, 0), (a + w, -b, 0), (a + w, b, 0)], [(a - w, -b, 0), (a + w, b, 0), (a - w, b, 0)], [(-b, a - w, .0016), (b, a - w, .0016), (b, a + w, .0016)], [(-b, a - w, .0016), (b, a + w, .0016), (-b, a + w, .0016)]]
                m.tris(P, np.tile((0., 0., 1.), (len(P), 3, 1)), '#7b6a55', METAL, **O)
            else:
                torn = how == 'hair'; c1, c2 = (('#5b4a38', '#7a6750') if torn else ('#cfc3a4', '#e0d7bd')); n = 14; a = np.linspace(0, TAU, 25)
                g = lambda u, v: np.stack([k * v * np.cos(u * TAU), k * v * np.sin(u * TAU), -.012 * (1 - v ** 2)], -1)
                T = []; V = g(*np.meshgrid(np.linspace(0, 1, 25), np.linspace(0, 1, 7), indexing='ij'))
                for i in range(24):
                    for b in range(6): T += [[V[i, b], V[i, b + 1], V[i + 1, b + 1]], [V[i, b], V[i + 1, b + 1], V[i + 1, b]]]
                T = np.array(T); T = T[np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) > 1e-9]
                if torn: edge = lambda q: np.hypot((q[..., 0] - .035) / .060, (q[..., 1] + .030) / .085) + .35 * np.sin(np.arctan2(q[..., 1] + .03, q[..., 0] - .035) * 3 + 1) - 1; T = pr.carve(T, edge); T = T[edge(T.mean(1)) > 0]
                col = lambda P: mix(c1, c2, (.5 + .5 * np.sin(P[..., 0] * 700) * np.sin(P[..., 1] * 700) * .3 + 1.2 * (fbm(P * 14 + 5, 3) - .5))[..., None]) * (.75 + .25 * np.clip((P[..., 1:2] / k + 1), 0, 1)); m.tris(T, np.tile((0., 0., 1.), (len(T), 3, 1)), col(T), CLOTH, **O)
                if torn: q = [(-.036, .050, .0), (-.012, .020, .012), (.004, -.010, .022), (.010, -.040, .018)]; strap(m, q, [.036, .044, .030, .004], (1, .3, 0), '#66543f', .0012, CLOTH, 2)
    pr.weather(m, j, .22)


def tallyboard(m, r):
    """By the door, where the farmers waited: a hole for each sack and a peg to say how many you were owed for."""
    j = len(m.P); W, H = .60, .80; z = .030
    for i in range(3): m.box((W / 3 - .005, H + r.uniform(-.006, .006), .018), tint('#3a3630', r, .92, 1.06), PAINT, 0, pos=((i - 1) * W / 3, 0, .021), **O)
    m.refine(j, lambda k: .42)          # it has to lean with the wall, or the chalk on it goes under
    for s in (-1, 1): m.box((W * .90, .050, .012), WOODC, WOOD, .003, pos=(0, s * .30, .006), **O); [nail(m, (x, s * .30, z), 2, 1, .0055, IRONL) for x in (-.24, .24)]
    chalk = lambda V: rgb('#d8cfb6') * (.62 + .42 * np.clip(noise(V * 60) * 1.7, 0, 1))[..., None]; words(m, 'SACKS', 0, .305, .062, chalk, z + .0016, .20, 1.15); m.box((.50, .0035, .0010), '#cfc5aa', PLAIN, 0, pos=(0, .285, z + .0015), **O)
    rows = (('HILL FARM', 7), ('DAM ROAD', 3), ('THE INN', 5), ('CHURCH', 2), ('SCHOOL', 1), ('OLD TOM', 0)); X = lambda i: -.020 + i * .0285
    for a, (name, n) in enumerate(rows):
        y = .215 - a * .092; words(m, name, -.160, y - .013, .026, chalk, z + .0016, .15, .92)
        for i in range(10): disc(m, X(i), y, .0052, z + .0016, '#0d0b09', 6)
        for i in range(n):
            with m.at((X(i), y, z - .006), pitch=90 + r.normal(0, 6), yaw=r.normal(0, 5)): m.lathe([(.0043, 0), (.0043, .031), (.0070, .034), (0, .046)], tint(('#b0553a', '#c9a878', '#5f8071')[a % 3], r, .85, 1.1), WOOD, 4, **O)
        m.box((.51, .0018, .0008), '#6d675a', PLAIN, 0, pos=(0, y - .046, z + .0012), **O) if a < 5 else None
    m.tube([(.235, -.345, z), (.238, -.40, z + .010), (.232, -.455, z + .004)], .0016, ROPE, LAID, 4, **O); nail(m, (.235, -.345, z), 2, 1, .0045)
    with m.at((.232, -.455, z + .004), roll=186): m.lathe([(.0045, 0), (.0040, .030), (.0070, .033), (.0066, .043), (0, .046)], '#b0553a', WOOD, 7, **O)
    pr.weather(m, j, .25)


def steelyard(m, r, up=.62):
    """Hung from a joist at the origin: a sack goes on the hook by the short arm, and one iron pear, walked out along the long one, weighs it."""
    j = len(m.P); y = -up; m.tube([(0, .05, 0), (0, -.030, 0)], .0080, IRONB, METAL, 7, **O); m.tube(loop(.022, 9, 'xy', (0, -.050, 0)), .0052, IRONB, METAL, 6, **O)
    n = int((up - .10) / .050); yy = np.linspace(-.080, y + .078, n)
    for i, q in enumerate(yy): a = np.linspace(0, TAU, 7); e = np.stack([.0095 * np.cos(a), .0285 * np.sin(a), a * 0], 1); e = e if i % 2 else e[:, [2, 1, 0]]; m.tube(e + (0, q, 0), .0032, IRONL, METAL, 3, **O)
    with m.at((0, y, 0), roll=-5.0):
        for s in (-1, 1): m.box((.030, .100, .0050), IRONB, METAL, .0015, pos=(0, .022, s * .017), fine=True, **O)
        m.tube([(0, .064, -.020), (0, .064, .020)], .0055, IRONL, METAL, 7, **O); m.tube([(0, .0, -.024), (0, 0, .024)], .0065, IRONL, METAL, 7, **O)
        V = [np.array([(x, sy * h, sz * t) for sy, sz in ((-1, -1), (-1, 1), (1, 1), (1, -1), (-1, -1))])[::-1] for x, h, t in ((-.150, .010, .008), (-.145, .022, .011), (-.05, .024, .012), (.03, .024, .012), (.12, .0135, .0085), (.70, .0085, .0060), (.705, .014, .009), (.722, .014, .009))]; skin(m, V, IRONB, METAL, 25); m.ball(.0160, IRONB, METAL, (.734, 0, 0), 1, 8, 5, **O)
        for i in range(27): x = .135 + i * .0207; h = .0055 if i % 5 else .0105; m.quad((x - .0008, .0065 - h, .0122 - .006 * x), (x + .0008, .0065 - h, .0122 - .006 * x), (x + .0008, .0075, .0122 - .006 * x), (x - .0008, .0075, .0122 - .006 * x), '#b7b2a4', METAL, (0, 0, 1), **O)
        m.tube(loop(.026, 9, 'yz', (-.125, -.012, 0)), .0050, IRONL, METAL, 6, **O); X = .345; m.tube(loop(.0205, 9, 'yz', (X, -.008, 0)), .0042, IRONL, METAL, 6, **O)
    c, s = C(math.radians(-5)), Sn(math.radians(-5)); px, py = X * c + .008 * s, y + X * s - .028; hx, hy = -.125 * c, y - .125 * s - .036
    with m.at((px, py, 0)): m.lathe([(.006, 0), (.0065, -.018), (.018, -.030), (.040, -.062), (.047, -.090), (.041, -.116), (.020, -.128), (0, -.130)], IRONB, METAL, 12, arc=359.99, **O)
    m.tube(curve([(hx, hy + .012, 0), (hx, hy - .070, 0), (hx + .006, hy - .135, 0), (hx + .040, hy - .175, 0), (hx + .078, hy - .140, 0), (hx + .076, hy - .112, 0)], 4), [.0075] * 9 + [.0085] * 4 + [.0080] * 4 + [.0065] * 2 + [.0045, .0015], IRONL, METAL, 6, **O); pr.rusty(m, j, .32, 26)


# -------------------------------------------------------------- the bakery ---
def trough(m, r, W=1.42):
    """The dough trough: dovetailed boards that slope out, on two trestle ends, and its lid, which was the table for shaping loaves, slid back against the wall. The last batch never came out: it has dried and split like a lakebed."""
    j = len(m.P); c = lambda: tint('#c39a67', r, .86, 1.05); y0, h, b0, b1, zc = .50, .30, .165, .255, .30; sl = math.atan2(b1 - b0, h); t = .022
    for s in (-1, 1):
        x = s * (W / 2 - .05)
        with m.at((x, 0, zc), yaw=90): sawn(m, [(-b0 + .004, y0), (b0 - .004, y0), (b1 - .004, y0 + h - .012), (b1 - .05, y0 + h + .010), (-b1 + .05, y0 + h + .010), (-b1 + .004, y0 + h - .012)], .026, c(), WOOD, .005); beam(m, (-.19, 0, -s * .045), (-.13, y0 + .03, -s * .045), .062, .036, c(), r); beam(m, (.19, 0, -s * .045), (.13, y0 + .03, -s * .045), .062, .036, c(), r); m.box((.34, .052, .030), c(), WOOD, .005, pos=(0, .19, -s * .045), fine=True, **O); m.box((.40, .050, .040), c(), WOOD, .006, pos=(0, y0 - .026, -s * .045), fine=True, **O)
    for z in (-1, 1):
        with m.at((0, y0 + h / 2, zc + z * (b0 + b1) / 2), pitch=z * math.degrees(sl)): m.box((W, h / C(sl) + .008, t), c(), WOOD, .006, fine=True, **O); [m.quad(*[(s * (W / 2 - .050) + a * .010, q + b * .017, z * (t / 2 + .0018)) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))][::z], '#7d5730', PLAIN, (0, 0, z), **O) for s in (-1, 1) for q in (-.105, -.035, .035, .105)]
    m.box((W - .08, .020, 2 * b0 + .02), c(), WOOD, .004, pos=(0, y0 + .006, zc), **O); beam(m, (-W / 2 + .06, .19, zc), (W / 2 - .06, .19, zc), .070, .024, c(), r)
    # what is left in it
    k = r.uniform(0, 30); X, Z = W - .13, .40; pts = np.stack([(r.random(26) - .5) * X, (r.random(26) - .5) * Z], 1)
    def top(u, v):
        x, z = (u - .5) * X, (v - .5) * Z; q = np.stack([x, z], -1); d = np.sort(np.linalg.norm(q[..., None, :] - pts, axis=-1), -1); e = d[..., 1] - d[..., 0]; lump = .105 * np.exp(-((x + .28) / .38) ** 2) + .055; edge = np.clip(np.minimum(.5 - np.abs(u - .5), 1) * 9, 0, 1); return np.stack([x, y0 + .016 + lump * (.35 + .65 * edge) - .020 * np.exp(-(e / .016) ** 2) + .012 * noise(np.stack([x * 9 + k, z * 9, x * 0], -1)), zc + z * (1 + .0 * v)], -1)
    n = (20, 8); g = lambda V: (rgb('#cfc2a0') * (.70 + .42 * np.clip((V[..., 1] - y0 - .02) / .14, 0, 1) + .18 * (noise(V * 22) - .5))[..., None]); m.grid(lambda u, v: top(u, 1 - v), *n, g, PLASTER, **O)
    # the lid
    with m.at((.03, y0 + h + .0045, .052), pitch=-84.5):
        for q in range(2): plank(m, (W + .05, .024, .272), '#cba571', (0, .0, .138 + q * .276), r, .005, .1, **O)
        for x in (-.46, .46): m.box((.07, .022, .47), c(), WOOD, .005, pos=(x, -.022, .276), fine=True, **O)
    with m.at((-.42, y0 + h + .013, zc + b1 - .015), yaw=12, pitch=6): m.box((.120, .0022, .085), '#83878a', METAL, 0, pos=(0, .002, -.030), **O); m.tube([(-.062, .004, .016), (-.02, .005, .016), (.02, .005, .016), (.062, .004, .016)], [.0105, .0125, .0125, .0105], '#8a5a36', WOOD, 8, **O)          # the scraper, on the rim where he put it down
    m.box((W, .80, .50), OAK, WOOD, 0, pos=(0, .40, zc)); pr.drop(m, .03); pr.weather(m, j, .30)


def rail(m, r):
    """What hung in reach of the board: two pins, tin cutters for the holidays, a jagging wheel, a whisk. The brush has shed."""
    j = len(m.P); W = 1.16; plank(m, (W, .072, .020), PINE, (0, 0, .010), r, .005, .2, nails=((-.92, 0), (.92, 0), (0, 0)), **O); z = .056
    X = (-.50, -.36, -.20, -.045, .115, .25, .37, .495)
    for x in X: pr.rod(m, [(x, .006, .018), (x, .004, .050), (x, .018, z + .006), (x, .030, z + .004)], .0034, BRASS, METAL, 4, 1)
    def cord(x, y): m.tube([(x, .010, z), (x - .007, (y + .010) / 2, z), (x, y, z), (x + .007, (y + .010) / 2, z), (x, .010, z)], .0017, ROPE, LAID, 3, **O)
    def pin(x, L, R, c, q):
        cord(x, -.030)
        with m.at((x, -.026, z), roll=q): turned(m, [(0, .002), (.0085, 0), (.0125, -.012), (.0118, -.045), (.0085, -.084), (R * .93, -.088), (R, -.100), (R * 1.0, -L + .100), (R * .93, -L + .088), (.0085, -L + .084), (.0118, -L + .045), (.0125, -L + .012), (.0085, -L), (0, -L)], c, 9, **O)
    pin(X[0], .48, .030, '#c59a63', 1.2); pin(X[1], .33, .019, '#b0834c', -2)
    def cutter(x, E, c, q, hh=.026, y=-.012):               # a strip of tin bent to a shape and soldered, with a strap to press on
        E = np.array([*E, E[0]], float); top_ = E[:, 1].max(); p = np.column_stack([E[:, 0], E[:, 1] - top_])
        cord(x, y - .006)
        with m.at((x, y, z - .010), roll=q):
            n = len(p); d = norm(np.gradient(p, axis=0)); o = np.column_stack([d[:, 1], -d[:, 0]]) * .0012; P, N = [], []
            for i in range(n - 1):
                for s, a in ((1, o), (-1, -o)): A, B = p[i] + a[i] * .5, p[i + 1] + a[i + 1] * .5; q4 = [(*A, -hh / 2), (*B, -hh / 2), (*B, hh / 2), (*A, hh / 2)]; nn = norm(np.array([*(o[i] + o[i + 1]) * s, 0.])); P += [[q4[0], q4[1], q4[2]], [q4[0], q4[2], q4[3]]]; N += [[nn] * 3] * 2
                A, B, C_, D_ = p[i] + o[i], p[i + 1] + o[i + 1], p[i + 1] - o[i + 1], p[i] - o[i]; q4 = [(*q_, hh / 2) for q_ in (A, B, C_, D_)]; P += [[q4[0], q4[1], q4[2]], [q4[0], q4[2], q4[3]]]; N += [[(0, 0, 1)] * 3] * 2
            m.tris(P, N, c, METAL, **O); lo = E[:, 1].min() - top_; X0 = [np.interp(lo * .5, *zip(*sorted(((b, a) for a, b in p if s * a > -.004)))) for s in (-1, 1)]; m.box((X0[1] - X0[0], .013, .0018), c, METAL, 0, pos=((X0[0] + X0[1]) / 2, lo * .5, -hh / 2 + .001), **O)
    a = np.arange(10) * TAU / 10 + math.pi / 2; star = [((.052 if i % 2 == 0 else .023) * C(q), (.052 if i % 2 == 0 else .023) * Sn(q)) for i, q in enumerate(a)]; cutter(X[2], star, '#9a9c98', 6)
    fish = [(.058, .0), (.040, .018), (.012, .025), (-.018, .015), (-.034, .004), (-.056, .023), (-.050, .0), (-.056, -.023), (-.034, -.004), (-.018, -.015), (.012, -.025), (.040, -.018)]; cutter(X[3], [(-y, x) for x, y in fish], '#8d8f8a', -4)
    bird = [(C(q) * .036, Sn(q) * .036) for q in np.linspace(0, TAU, 15)[:-1]]; cutter(X[4], bird, '#a3a29a', 0, .030)
    # the jagging wheel, for pie edges
    cord(X[5], -.024)
    with m.at((X[5], -.020, z), roll=3): turned(m, [(0, 0), (.0085, -.002), (.0110, -.030), (.0080, -.066), (.0105, -.088), (.0055, -.094)], '#8a5a36', 8, **O); m.tube([(0, -.090, 0), (0, -.128, .0)], .0040, BRASS, METAL, 6, **O); q = np.linspace(0, TAU, 25); R = .0225 + .0025 * (np.arange(25) % 2); [m.tris([[(0, -.142, sz * .003), *((R[i + b] * C(q[i + b]), -.142 + R[i + b] * Sn(q[i + b]), sz * .0015) for b in (0, 1))] for i in range(24)], np.tile((0., 0., sz), (24, 3, 1)), '#b08a4a', METAL, **O) for sz in (1., -1.)]
    # whisk
    cord(X[6], -.020)
    with m.at((X[6], -.016, z), roll=-2):
        m.tube([(0, 0, 0), (0, -.012, 0), (0, -.115, 0), (0, -.120, 0)], [.004, .0075, .0080, .0060], '#7d8184', METAL, 8, **O)
        for i in range(4): a = i * math.pi / 4; m.tube([(u * C(a), v, u * Sn(a)) for u, v in ((.005, -.110), (.018, -.165), (.036, -.225), (.034, -.262), (.0, -.285), (-.034, -.262), (-.036, -.225), (-.018, -.165), (-.005, -.110))], .0011, '#9a9da0', METAL, 3, **O)
    # the brush
    cord(X[7], -.018)
    with m.at((X[7], -.014, z), roll=2):
        m.box((.030, .150, .010), '#b0834c', WOOD, .004, pos=(0, -.075, 0), fine=True, **O); m.box((.046, .034, .014), '#8d8f8a', METAL, .002, pos=(0, -.160, 0), **O)
        for i in range(9): x = -.020 + i * .005; L = (.058, .061, .055, .012, .060, .057, .020, .059, .054)[i]; m.box((.0044, L, .0085), tint('#cbb78d', r, .7, 1.05), CLOTH, 0, pos=(x, -.177 - L / 2, r.normal(0, .001)), **O)
    pr.weather(m, j, .25)


def tallysticks(m, r):
    """How a street that was paid by the month kept straight with its baker: a hazel stick split down the middle, a notch cut across both halves for each loaf. You kept one half. These are his."""
    j = len(m.P); plank(m, (.98, .058, .018), OAK, (0, 0, .009), r, .004, .3, nails=((-.95, .3), (.95, -.3)), **O); m.refine(j, lambda k: .6); ink = '#e2d8bd'          # the wall it's on leans and bulges, so the board has to give a little too
    names = ('INN', 'SCHOOL', 'MILL', 'LONG', 'DOBBS', 'TOM'); X = np.linspace(-.40, .40, 6)
    for i, (x, name, k) in enumerate(zip(X, names, (2, 2, 1, 1, 2, 0))):
        words(m, name, x, .0068, .0165, ink, .0197, .16, .95); a = np.array((x, -.012, .016)); m.tube([a, a + (0, .002, .020), a + (0, .008, .033)], [.0030, .0028, .0022], IRONB, METAL, 5, **O)
        for q in range(k):
            L = r.uniform(.20, .30); w = r.uniform(.0085, .0115); n = int(r.integers(4, 13)); zz = .024 + q * .0095; lean = (q - (k - 1) / 2) * 7 + r.normal(0, 2)
            ys = -.026 - .0135 * np.arange(n) - .004 * (np.arange(n) // 5) * 2; ys = ys[ys > -L + .03]; E = [(w * .8, -L), (w, -L + .012)]          # up the notched side
            for y in ys[::-1]: E += [(w, y - .0034), (w * .28, y - .0004), (w, y + .0020)]
            E += [(w, .006), (w * .5, .012), (-w * .5, .012), (-w, .006), (-w * 1.05, -L * .5), (-w, -L + .006)]
            with m.at((x, -.0145, zz), roll=lean): flatcut(m, E, .0070, tint(('#cda66f', '#b98f58', '#d8b884')[q % 3], r, .85, 1.0)); m.box((.0030, L * .96, .0060), '#5b4530', CLOTH, 0, pos=(-w * 1.02, -L / 2, .0030), **O); disc(m, 0, .0015, .0042, .0086, '#1c130c', 6)
    pr.weather(m, j, .20)


def sheaf(m, r):
    """The harvest loaf: a wheatsheaf in salt dough, baked hard, varnished, and never eaten. He made one each September for the church and kept the best. Even the mouse is there."""
    j = len(m.P); golden = lambda V: mix('#6f3d16', '#d59a48', np.clip(3.2 * (fbm(V * 9 + 2, 3) - .32), 0, 1)[..., None]); a = np.linspace(0, TAU, 29)[:-1]
    sawn(m, [(.270 * C(q), .362 * Sn(q)) for q in a], .022, '#6d4a2c', WOOD, .006); m.P[-1] = m.P[-1] + m.stack[-1][0] @ np.array((0, 0, .013)); m.tube(loop(.017, 9, 'xy', (0, .366, .014)), .0030, IRONB, METAL, 5, **O); hook(m, 0, .376, .028, .020)
    z = .025; j1 = len(m.P)
    def slab(u, v):                                          # the bed it all lies on: broad at the head, waisted, spread at the foot
        y = -.295 + v * .55; w = np.interp(y, [-.295, -.27, -.17, -.075, -.02, .06, .15, .225, .255], [.150, .152, .112, .062, .078, .150, .195, .165, .02]); x = (u * 2 - 1); return np.stack([x * w, y, z + .030 * np.sqrt(np.clip(1 - np.abs(x) ** 2.4, 0, 1)) * np.interp(y, [-.295, -.28, .2, .255], [.3, 1, 1, .2])], -1)
    m.grid(slab, 16, 22, golden, CLOTH, **O)
    for i in range(13):                                      # stalks
        q = (i - 6) / 6; x0, x1 = q * .148, q * .052; w = r.uniform(.0048, .0068); lay = .0275 * math.sqrt(1 - q * q * .72); y0 = -.300 - r.uniform(-.004, .018); m.tube([(x0 * 1.03, y0, z + lay + .001), (x0 * .72 + x1 * .28, -.200, z + lay + .003), (x1, -.085, z + lay + .003)], [w, w * .95, w * .8], mix('#a86a2c', '#e0ae60', r.random()), CLOTH, 7, **O)
    for q, y in ((0, -.088), (1, -.070)):                    # the plait that ties it
        t = np.linspace(0, 1, 43); m.tube(np.stack([-.070 + t * .140, y + .0045 * np.sin(t * TAU * 3.5 + q * math.pi), z + .012 + .030 * np.sqrt(1 - (2 * t - 1) ** 2 * .88) + .0035 * np.cos(t * TAU * 3.5 + q * math.pi) - .010 * np.abs(2 * t - 1) ** 8], 1), .0082 * np.clip(1.02 - np.abs(2 * t - 1) ** 14, .15, 1) ** .5, mix('#b87a34', '#e6b768', .35 + .4 * q), CLOTH, 10, **O)
    ears = [(row_, q, a_) for row_, n, sp in ((0, 11, 74), (1, 10, 66), (2, 8, 54), (3, 3, 26)) for i in range(n) for a_ in [(-sp + 2 * sp * i / (n - 1))] for q in [(.205, .150, .095, .040)[row_] + r.normal(0, .006)]]
    for i, (row_, q, a_) in enumerate(ears):                  # and the ears, laid from the outside in, each row over the feet of the last
        x, y = q * 1.02 * Sn(math.radians(a_)), .020 + q * .92 * C(math.radians(a_)); lift = z + (.0125, .022, .034, .041)[row_]
        if i == 24:                                          # one has been knocked off since, and it's white inside
            m.ball(.019, '#efe4c8', CLOTH, (x + .004, y + .03, lift - .004), 1.5, 7, 5, **O); continue
        L = r.uniform(.104, .120); prof = [(0, 0)]; n = 4 if row_ > 1 else 3
        for k in range(n): t = k / n; w = .0195 * math.sin((.22 + .72 * t) * math.pi) ** .7; prof += [(w, L * (t + .50 / n)), (w * .55, L * (t + .98 / n))]
        prof += [(0, L * 1.06)]; roll = -a_ * .90 + r.normal(0, 4)
        with m.at((x, y, lift), roll=roll), m.at(pitch=7): m.lathe(prof, '#ffffff', CLOTH, 10, crease=50, arc=180, **O); e = pr.local(m, -1); m.C[-1] = mix('#5f3210', '#e9b75c', np.clip(e[..., 2:] / .0195 * .95 + .16 * np.sin(e[..., 1:2] * n / L * TAU), 0, 1)) * r.uniform(.78, 1.12) * (1 - .30 * np.clip(e[..., 1:2] / L - .55, 0, 1))
        with m.at((x, y, lift + .003), roll=roll), m.at(pitch=7): m.tube([(0, L * .9, 0), (.003, L * 1.34, .002)], [.0015, .0006], '#c98f3c', CLOTH, 3, **O) if row_ < 1 else None
    with m.at((.040, -.140, z + .036), roll=58):              # the mouse, for luck
        m.ball(.0135, '#b87a34', CLOTH, (0, 0, .004), 1.5, 16, 10, **O); m.ball(.0092, '#c98a40', CLOTH, (0, .022, .005), 1.15, 14, 9, **O); [m.ball(.0050, '#d99c50', CLOTH, (s * .0065, .021, .0135), .9, 10, 6, **O) for s in (-1, 1)]; [disc(m, s * .0040, .0275, .0011, .0142, '#1d120a', 5) for s in (-1, 1)]; m.tube(curve([(0, -.016, .003), (.006, -.034, .001), (-.004, -.050, .001), (.003, -.066, .001)], 3), [.0026] * 4 + [.0020] * 3 + [.0014] * 3, '#b87a34', CLOTH, 4, **O)


def irons(m, r, L=1.92):
    """What he worked the oven with: a rake to draw the embers, an iron hook, and the scuffle, a wet rag on a chain that swabbed the floor of it clean before the bread went in."""
    j = len(m.P)
    for x in (-L * .27, L * .27):
        with m.at((x, 0, 0), yaw=-90): sawn(m, [(.0, -.245), (.024, -.245), (.034, -.225), (.050, -.205), (.090, -.196), (.100, -.150), (.082, -.150), (.078, -.172), (.046, -.172), (.036, -.120), (.050, -.105), (.090, -.096), (.100, -.050), (.082, -.050), (.078, -.072), (.046, -.072), (.036, -.020), (.050, -.005), (.090, .004), (.100, .050), (.082, .050), (.078, .028), (.046, .028), (.030, .075), (.0, .080)], .030, OAK, WOOD, .003)
        for y in (.055, -.225): nail(m, (x, y, .0265), 2, 1, .0060)
    z = .063
    y = .0445; q = np.linspace(0, 1, 7); m.tube(np.stack([-L / 2 + .02 + q * (L - .16), y + .003 * np.sin(q * 9), z + 0 * q], 1), [.0130, .0145, .0150, .0150, .0148, .0140, .0125], '#a98353', WOOD, 8, **O)          # the rake
    m.tube([(L / 2 - .165, y, z), (L / 2 - .05, y, z), (L / 2 + .02, y, z)], [.0165, .0150, .0090], IRONB, METAL, 8, **O); a = np.radians(np.linspace(-90, 90, 9)); E = [(.105 * C(t), .105 * Sn(t)) for t in a]
    with m.at((L / 2 + .018, y + .010, z), yaw=-90): sawn(m, E, .007, IRONB, METAL, .002)
    y = -.0645; m.tube([(-L / 2 + .16, y, z), (0, y - .002, z), (L / 2 - .20, y, z), (L / 2 - .06, y, z), (L / 2 - .02, y - .010, z), (L / 2 - .005, y - .035, z + .002), (L / 2 - .010, y - .060, z + .004)], [.0068] * 5 + [.0060, .0030], IRONL, METAL, 7, **O); m.tube(loop(.026, 11, 'xy', (-L / 2 + .134, y, z)), .0062, IRONL, METAL, 5, **O)          # the hook
    y = -.1555; m.tube(np.stack([-L / 2 + .10 + q * (L - .34), y + .003 * np.sin(q * 7 + 2), z + 0 * q], 1), [.0120, .0140, .0145, .0150, .0148, .0145, .0135], '#93714a', WOOD, 8, **O); e = np.array((L / 2 - .235, y, z)); m.lathe([(.0160, -.03), (.0170, 0), (.0165, .03)], IRONB, METAL, 9, **O); s_ = pr.local(m, -1); R0, t0 = m.stack[-1]; m.P[-1] = (np.stack([s_[..., 1], -s_[..., 0], s_[..., 2]], -1) + e - (.02, 0, 0)) @ R0.T + t0; n_ = m.N[-1] @ R0; m.N[-1] = np.stack([n_[..., 1], -n_[..., 0], n_[..., 2]], -1) @ R0.T
    for i in range(4): a = np.linspace(0, TAU, 7); k = np.stack([a * 0, .0135 * np.sin(a), .0060 * np.cos(a)], 1); k = k if i % 2 else k[:, [2, 1, 0]]; m.tube(k + e + (.012 + .002 * i, -.010 - .0205 * i, 0), .0026, IRONL, METAL, 3, **O)
    o = e + (.018, -.085, 0); m.lathe([(0, .012), (.013, .008), (.019, -.010), (.016, -.022)], '#4f4333', CLOTH, 9, **O); m.P[-1] = m.P[-1] + R0 @ (o + (0, -.002, 0))
    for i in range(9):                                      # rags, stiff with ash
        a = i * 2.4; d = np.array([C(a), 0, Sn(a) * .55]); LL = r.uniform(.17, .30); w = r.uniform(.016, .030); strap(m, [o + d * .008 + (0, -.010, 0), o + d * .030 + (0, -LL * .35, 0), o + d * r.uniform(.022, .050) + (0, -LL * .7, 0), o + d * r.uniform(.03, .06) + (0, -LL, 0)], [w * .5, w, w * .9, w * .7], (C(a + 1.4), 0, Sn(a + 1.4)), tint(('#7d6c50', '#5c4f3c', '#8f8264')[i % 3], r, .8, 1.1), .0022, CLOTH, 1)
    pr.weather(m, j, .30); pr.rusty(m, j, .35, 22)


def pricelist(m, r, W=.92, H=1.18):
    """Over the shop, where a queue could read it. The last price has been painted out and never painted in."""
    j = len(m.P); c = '#2f3a33'
    for i in range(4): m.box((W / 4 - .004, H, .020), tint(c, r, .92, 1.06), PAINT, 0, pos=((i - 1.5) * W / 4, 0, .024), **O)
    m.refine(j, lambda k: .45)          # it has to lean with the wall, or the paint on it goes under
    t = .050
    for s in (-1, 1): m.box((W + 2 * t, t, .036), '#b98a3f', PAINT, .008, pos=(0, s * (H / 2 + t / 2), .026), fine=True, **O); m.box((t, H, .036), '#b98a3f', PAINT, .008, pos=(s * (W / 2 + t / 2), 0, .026), fine=True, **O)
    z = .0358; g = lambda V: rgb('#d9ab55') * (.70 + .5 * noise(V * 50))[..., None]; w = lambda V: rgb('#e6dcc0') * (.66 + .42 * np.clip(noise(V * 40) * 1.8, 0, 1))[..., None]
    words(m, 'BREAD', 0, .385, .115, g, z, .20, 1.15); m.box((.54, .004, .001), '#d9ab55', PLAIN, 0, pos=(0, .350, z), **O)
    for i, (n, p) in enumerate((('LOAF', '4'), ('COTTAGE', '4'), ('RYE', '7'), ('ROLLS', '1'), ('BUNS', '2'), ('SEED', ''))):
        y = .245 - i * .122; adv = (sum(pr.capital(q)[1] + .15 for q in n) - .15) * .062; words(m, n, -.390 + adv / 2, y, .062, w, z, .15)
        if p: words(m, p, .33, y, .070, w, z, .15)
        x0 = -.390 + adv + .035; [disc(m, x, y + .006, .0042, z, '#a89f86', 4) for x in np.arange(x0, .275, .055)]
    y = .245 - 5 * .122; m.quad((.285, y - .010, z), (.385, y - .016, z), (.392, y + .078, z), (.280, y + .072, z), '#3d4a41', PLAIN, (0, 0, 1), **O); stroke(m, [(.288, y + .020), (.386, y + .014)], .012, z + .0015, '#4a584e'); stroke(m, [(.284, y + .050), (.384, y + .055)], .012, z + .0015, '#45534a')
    for s in (-1, 1):                                        # an ear of wheat up each side of the name
        for k in range(6): m.tris([[(s * (.345 + .004 * k), .392 + k * .017, z), (s * (.345 + .004 * k) + s_ * .016, .402 + k * .017, z), (s * (.345 + .004 * k) + s_ * .008, .418 + k * .017, z)] for s_ in (-1, 1)], np.tile((0., 0., 1.), (2, 3, 1)), g(np.zeros((2, 3, 3)) + (0, k, s)), PLAIN, **O)
        stroke(m, [(s * .335, .360), (s * .345, .40), (s * .367, .500)], .004, z, '#b98a3f')
    for s in (-1, 1): x = s * .30; m.tube([(x, H / 2 + t + .11, -.004), (x, H / 2 + t + .112, .024), (x, H / 2 + t + .125, .032)], [.0062, .0058, .0042], IRONB, METAL, 6, **O); m.tube(loop(.012, 9, 'xy', (x, H / 2 + t + .008, .026)), .0030, IRONL, METAL, 4, **O); [m.tube((lambda a: np.stack([(a * 0 if k % 2 else .0075 * np.cos(a)) + x, H / 2 + t + .033 + k * .031 + .0210 * np.sin(a), (.0075 * np.cos(a) if k % 2 else a * 0) + .026], 1))(np.linspace(0, TAU, 7)), .0024, IRONL, METAL, 3, **O) for k in range(3)]


# -------------------------------------------------------------- the school ---
def abacus(m, r, W=.86, H=1.26):
    """The ball frame, for the small ones: eight wires of ten. Somebody was in the middle of a sum. The beads were painted; the wires have rusted, and one has let its beads go."""
    j = len(m.P); c = lambda: tint('#a9743f', r, .88, 1.05); zc = .24
    for s in (-1, 1): x = s * (W / 2 - .02); beam(m, (x, .02, zc), (x, H, zc), .036, .044, c(), r, .007); beam(m, (x, .020, zc - .20), (x, .020, zc + .20), .046, .040, c(), r, .008); [beam(m, (x, .035, zc + q * .17), (x, .23, zc + q * .012), .028, .026, c(), r) for q in (-1, 1)]; m.ball(.026, c(), WOOD, (x, H + .022, zc), 1, 7, 4, **O)
    m.box((W - .04, .046, .040), c(), WOOD, .007, pos=(0, H - .03, zc), fine=True, **O); m.box((W - .06, .040, .034), c(), WOOD, .007, pos=(0, .40, zc), fine=True, **O); w = W / 2 - .038; cols = ('#b0402f', '#d9a63c', '#3f6f86', '#5f8a55', '#d8cdb2', '#b0402f', '#d9a63c', '#3f6f86', '#5f8a55', '#77506b')
    left = (10, 10, 7, 10, 4, 0, 10, 6)
    for i in range(8):
        y = H - .100 - i * .092; m.tube([(-w, y, zc), (0, y - .002, zc), (w, y, zc)], .0024, '#7a5a42', METAL, 4, **O); P = []
        for k in range(10):
            if i == 3 and k in (4, 5, 6): continue           # cracked, and gone
            x = -w + .024 + k * .0405 if k < left[i] else w - .024 - (9 - k) * .0405; P.append((x + r.normal(0, .001), y))
        for x, y in P:
            with m.at((x, y, zc), roll=90): m.lathe([(.0050, -.0175), (.0225, -.0080), (.0225, .0080), (.0050, .0175)], tint(cols[i], r, .82, 1.10), CLOTH, 5, crease=80, **O)
    m.box((W, H, .40), OAK, WOOD, 0, pos=(0, H / 2, zc)); pr.drop(m, .04); pr.weather(m, j, .28); pr.rusty(m, j, .5, 40)


def alphabet(m, r, L=3.62):
    """The letters, on a lath above the blackboard, so you always sat under them. Not all of them are there now."""
    j = len(m.P); n = 26; pitch = L / n
    for i in range(5): plank(m, (L / 5 - .002, .024, .010), '#8a6a45', ((i - 2) * L / 5, .078, .006), r, .002, .10, nails=((-.9, 0),) if i % 2 else (), **O)
    for i, ch in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZ'):
        x = -L / 2 + (i + .5) * pitch; w, h = pitch - .012, .168
        if ch in 'QXZ': disc(m, x, .078, .0042, .0122, IRONB, 6, METAL); continue
        if ch == 'J':                                        # hangs by one corner
            with m.at((x - w / 2 + .010, .080, .0155), roll=-21), m.at((-.010, .006, 0)):
                m.quad((0, -h, .010), (w, -h, .022), (w, 0, .008), (0, 0, 0), '#e2d5b4', CLOTH, (0, 0, 1), **O); m.quad((w, -h, .021), (0, -h, .009), (0, 0, -.001), (w, 0, .007), '#b9ad90', CLOTH, (0, 0, -1), **O); q = lambda x, y: .0020 + .010 * (-y / h) + .012 * (x / w)
                P = [(w * .60, -.036), (w * .60, -.078), (w * .575, -.093), (w * .50, -.099), (w * .425, -.094), (w * .40, -.080)]; [m.quad((a[0] - n[0], a[1] - n[1], q(*a)), (a[0] + n[0], a[1] + n[1], q(*a)), (b[0] + n1[0], b[1] + n1[1], q(*b)), (b[0] - n1[0], b[1] - n1[1], q(*b)), '#9c3a2c', PLAIN, (0, 0, 1), **O) for a, b, n, n1 in zip(P, P[1:], *(lambda g: (g, g[1:]))([(lambda d: (d[1] * .0055, -d[0] * .0055))(norm(np.array(P[min(i + 1, 5)]) - np.array(P[max(i - 1, 0)]))) for i in range(6)]))]
            nail(m, (x - w / 2 + .010, .080, .0165), 2, 1, .0042); continue
        tone = tint(('#e8dfc6', '#e2d5b4', '#dfd8c4')[int(r.integers(3))], r, .90, 1.02); curl = r.uniform(.0, .030) * (r.random() < .5); q = np.array([(0, 0), (.62, .15), (.86, .5), (1, 1)]); y1 = .084; ink = ('#9c3a2c', '#2f5a78', '#3f6b4a')[i % 3]
        with m.at((x, 0, .0125), roll=r.normal(0, 1.1)):
            P = [(y1 - v * h, .0008 + curl * z ** 2) for v, z in q]
            for (a, za), (b, zb) in zip(P, P[1:]): m.quad((-w / 2, b, zb), (w / 2, b, zb), (w / 2, a, za), (-w / 2, a, za), tone * (1 if za == P[0][1] else .93 if zb < curl * .8 + .0008 or not curl else .80), CLOTH, **O); m.quad((w / 2, b, zb), (-w / 2, b, zb), (-w / 2, a, za), (w / 2, a, za), tone * .6, CLOTH, **O)
            words(m, ch, 0, y1 - .098, .072, lambda V: rgb(ink) * (.8 + .4 * noise(V * 60))[..., None], .0026, wide=1.15, thick=1.15); m.box((w - .024, .0028, .0008), ink, PLAIN, 0, pos=(0, y1 - .112, .0022 + curl * .05), **O); [disc(m, s * (w / 2 - .010), y1 - .010, .0040, .0030, BRASS, 5, METAL) for s in (-1, 1)]


def clock(m, r):
    """The school clock. It ran until the water got to the works."""
    j = len(m.P); W_ = '#5a3420'
    m.box((.215, .175, .080), W_, WOOD, .008, pos=(0, -.2675, .042), fine=True, **O); m.box((.245, .024, .096), W_, WOOD, .006, pos=(0, -.352, .049), fine=True, **O); m.box((.150, .030, .070), W_, WOOD, .008, pos=(0, -.376, .038), fine=True, **O)
    for s in (-1, 1): flatcut(m, [(s * x, y) for x, y in [(.105, -.10), (.105, -.225), (.130, -.222), (.152, -.200), (.140, -.172), (.165, -.10)]][::s], .040, W_, z=.020)
    with m.at(pitch=90): m.lathe([(0, .060), (.200, .060), (.206, .066), (.206, .074), (.198, .086), (.186, .092), (.172, .090), (.166, .080), (.164, .070)][::-1][:8], W_, WOOD, 26, arc=359.99, crease=30, flip=True, **O); m.lathe([(.206, .0), (.206, .070)], W_, WOOD, 26, arc=359.99, **O); m.lathe([(.168, .078), (.170, .088), (.164, .091), (.160, .080)], BRASS, METAL, 26, arc=359.99, flip=False, **O)
    a = np.linspace(0, TAU, 27); T, K = [], []; tide = -.045   # the dial: enamel, brown up to where the water stood longest
    for i in range(26):
        A, B = (np.array((.166 * C(q), .166 * Sn(q), .0725)) for q in a[i:i + 2]); T.append([(0, 0, .0725), A, B])
    T = pr.carve(pr.carve(pr.carve(np.array(T), lambda q: q[..., 1] - tide), lambda q: q[..., 1] - tide - .006), lambda q: q[..., 1] + .11); y = T.mean(1)[:, 1]; col = np.where((y > tide + .006)[:, None], rgb('#ece3ca'), np.where((y > tide)[:, None], rgb('#8d7446'), np.where((y > -.11)[:, None], rgb('#cbb98f'), rgb('#ad986c')))); m.tris(T, np.tile((0., 0., 1.), (len(T), 3, 1)), np.repeat(col[:, None], 3, 1), PLAIN, **O)
    z = .0742; dark = '#2a2320'
    def mark(q, r0, r1, w): d = np.array((Sn(q), C(q))); n = np.array((d[1], -d[0])); A = [d * r0 - n * w, d * r0 + n * w, d * r1 + n * w, d * r1 - n * w]; m.quad(*[(*p, z) for p in A], dark, PLAIN, (0, 0, 1), **O)
    for i in range(60):
        if i % 5: mark(i * TAU / 60, .150, .156, .0006)
    for i, n in enumerate((3, 1, 2, 3, 4, 1, 3, 4, 5, 4, 2, 3)):                                    # roman, as strokes
        q = i * TAU / 12
        with m.at((0, 0, 0), roll=-math.degrees(q)):
            t = {0: 'XII', 1: 'I', 2: 'II', 3: 'III', 4: 'IIII', 5: 'V', 6: 'VI', 7: 'VII', 8: 'VIII', 9: 'IX', 10: 'X', 11: 'XI'}[i]; wd = {'I': .0062, 'V': .0125, 'X': .0125}; x = -sum(wd[c] for c in t) / 2
            for c in t:
                e = x + wd[c]; mid = (x + e) / 2
                for (xa, ya), (xb, yb), w in {'I': [((mid, .114), (mid, .142), .0017)], 'V': [((x + .002, .142), (mid + .001, .114), .0018), ((e - .002, .142), (mid, .114), .0008)], 'X': [((x + .001, .142), (e - .001, .114), .0018), ((e - .002, .142), (x + .002, .114), .0008)]}[c]: m.quad((xb - w, yb, z), (xb + w, yb, z), (xa + w, ya, z), (xa - w, ya, z), dark, PLAIN, (0, 0, 1), **O)
                x = e
    for q, L, w, zz in ((math.radians(290), .092, .0052, .0765), (math.radians(246), .138, .0036, .0790)):          # twenty to ten or so
        with m.at((0, 0, zz), roll=-math.degrees(q)): flatcut(m, [(-w * .5, -.024), (w * .5, -.024), (w * .7, 0), (w * .5, L * .62), (w * 1.35, L * .74), (0, L), (-w * 1.35, L * .74), (-w * .5, L * .62), (-w * .7, 0)], .0012, '#231d1a', METAL)
    m.ball(.0072, BRASS, METAL, (0, 0, .0805), .6, 8, 4, **O)
    # the little door, and the bob behind it, not swinging
    m.quad((-.076, -.325, .0835), (.076, -.325, .0835), (.076, -.216, .0835), (-.076, -.216, .0835), '#17110d', PLAIN, (0, 0, 1), **O); [m.box(q, W_, WOOD, .003, pos=p, **O) for q, p in (((.170, .014, .010), (0, -.330, .087)), ((.170, .014, .010), (0, -.222, .0865)), ((.014, .094, .010), (-.078, -.276, .087)), ((.014, .094, .010), (.078, -.276, .087)))]
    m.quad((-.0022, -.27, .0855), (.0022, -.27, .0855), (.0022, -.218, .0855), (-.0022, -.218, .0855), BRASS, METAL, (0, 0, 1), **O); disc(m, 0, -.290, .027, .0872, '#b58a3e', 14, METAL); disc(m, -.004, -.286, .015, .0888, '#d1a653', 10, METAL)
    pr.weather(m, j, .15)


def monitors(m, r):
    """Whose turn it was, that week. The bell had two, because nobody would give it up."""
    j = len(m.P); W, H = .62, .56; t = .034; m.box((W, H, .014), '#c49a63', WOOD, .003, pos=(0, 0, .012), **O)
    for s in (-1, 1): m.box((W + 2 * t, t, .024), '#5f8071', PAINT, .005, pos=(0, s * (H + t) / 2, .014), fine=True, **O); m.box((t, H, .024), '#5f8071', PAINT, .005, pos=(s * (W + t) / 2, 0, .014), fine=True, **O)
    z = .0208; ink = lambda V: rgb('#33291f') * (.8 + .5 * noise(V * 60))[..., None]; words(m, 'MONITORS', 0, .205, .042, ink, z, .20, 1.1); m.box((.46, .0028, .001), '#33291f', PLAIN, 0, pos=(0, .190, z), **O); tag = 0
    for i, (job, who) in enumerate((('BELL', ('Tom', 'Mary')), ('INK', ('Theo',)), ('MILK', ('Millie',)), ('COAL', ()), ('BOATS', ('Tess',)))):
        y = .128 - i * .083; adv = (sum(pr.capital(q)[1] + .15 for q in job) - .15) * .032; words(m, job, -.278 + adv / 2, y - .012, .032, ink, z, .15)
        for k in range(2):
            x = -.040 + k * .185; m.tube([(x, y + .012, .016), (x, y + .011, .028), (x, y + .008, .034), (x, y + .015, .038)], .0020, BRASS, METAL, 3, **O)
            if k >= len(who): continue
            w = .135; c = tint(('#ece2c8', '#e3d3a8', '#d9dcc8')[tag % 3], r, .94, 1.03)
            with m.at((x, y + .010, .0325), roll=r.normal(0, 3.5), pitch=-4):
                flatcut(m, [(-w / 2, -.052), (w / 2, -.052), (w / 2, -.012), (w / 2 - .014, .004), (-w / 2 + .014, .004), (-w / 2, -.012)], .0016, c, CLOTH, back=True); disc(m, 0, -.003, .0038, .0032, '#4a3a28', 6); written(m, who[k], -w / 2 + .016, -.041, .0165, .0030, .0032, ('#2f3f6a', '#7a2f2a', '#2f5a3c')[tag % 3])
            tag += 1
    for s in (-1, 1): nail(m, (s * .30, H / 2 + t / 2, .026), 2, 1, .0060, BRASS)
    pr.weather(m, j, .22)


def shoal(m, r, up=.0):
    """Hung from a joist at the origin, cut out of cigar-box wood and painted by whoever had finished their sums: a shoal, turning in the draught. It was a shoal before the water came."""
    c = ROPE; m.tube([(0, .02, 0), (0, -.012, 0), (.006, -.022, 0), (0, -.030, 0)], .0024, IRONB, METAL, 5, **O); th = lambda a, b: m.tube([a, b], .0011, c, CLOTH, 3, **O)
    def fish(p, L, a, b, yaw, tail=.30, fin=1.0):
        """Its thread at p, over its middle."""
        top = np.array([(.50, .02), (.42, .13), (.26, .215), (.05, .235), (-.16, .16), (-.31, .055), (-.50, .20)]); bot = np.array([(-.44, .0), (-.50, -.19), (-.31, -.050), (-.12, -.17), (.10, -.215), (.30, -.165), (.44, -.07)]); E = np.concatenate([bot, top]) * (L, L * fin)
        with m.at(p, yaw=yaw, roll=r.normal(0, 4)), m.at((0, -.235 * L * fin + .002, 0)):
            j = len(m.P); flatcut(m, E, .0055, a, PAINT, z=-.00275, back=True)
            for s in (-1, 1):
                with m.at(yaw=0 if s > 0 else 180):
                    f = s; z = .0044; [stroke(m, [(f * x * L, -.12 * L * fin), (f * (x - .03) * L, 0), (f * x * L, .13 * L * fin)], .028 * L / .24 * .5 + .004, z, b) for x in (.18, .02, -.12)]; disc(m, f * .345 * L, .055 * L * fin, .030 * L, z, '#efe6cd', 7); disc(m, f * .350 * L, .055 * L * fin, .014 * L, z + .0016, '#1d1a18', 6); stroke(m, [(f * .48 * L, -.02 * L), (f * .41 * L, -.045 * L)], .004, z, '#1d1a18')
    # a bar with a bar hung from each end, and something from every end of those
    d = lambda a, L: np.array((C(math.radians(a)) * L, 0, Sn(math.radians(a)) * L)); A = np.array((0., -.13, 0)); th((0, -.028, 0), A); u = d(24, .30); rod(m, [A - u - (0, .012, 0), A + (0, .008, 0), A + u - (0, .012, 0)], .0042, '#a98353', WOOD, 5, 2)
    B1, B2 = A - u - (0, .11, 0), A + u - (0, .19, 0); th(A - u - (0, .012, 0), B1); th(A + u - (0, .012, 0), B2); v, w = d(-38, .20), d(80, .17)
    for B, e in ((B1, v), (B2, w)): rod(m, [B - e - (0, .010, 0), B + (0, .006, 0), B + e - (0, .010, 0)], .0036, '#a98353', WOOD, 5, 2)
    for o, drop_, L, a, b, yaw, fin in ((B1 - v, .10, .205, '#b0503a', '#e4c98a', -20, 1.0), (B1 + v, .17, .165, '#d9a63c', '#8a4a2a', 60, 1.2), (B2 - w, .13, .150, '#3f6f86', '#d8e0d4', 15, .85), (B2 + w, .06, .185, '#5f8a55', '#e4c98a', -50, 1.1), (A, .33, .135, '#d8cdb2', '#a83f3f', 35, .9)):
        o = o - (0, .010 * (o is not A), 0); q = o - (0, drop_, 0); th(o, q); fish(tuple(q), L, a, b, yaw, fin=fin)


def nature(m, r):
    """The nature shelf. Everybody brought something. The labels were the teacher's; the ink ran."""
    j = len(m.P); W, D = .92, .20; m.box((W, .022, D), '#a9743f', WOOD, .005, pos=(0, -.011, D / 2), fine=True, **O); y0 = .0
    for x in (-.34, .34):
        with m.at((x, 0, 0), yaw=-90): sawn(m, [(0, -.17), (.022, -.165), (.040, -.120), (.085, -.075), (.150, -.050), (.165, -.022), (0, -.022)], .020, '#8a5a30', WOOD, .003)
    m.box((W, .014, .008), '#8a5a30', WOOD, .002, pos=(0, .007, D - .006), **O)
    # a nest, with nothing in it
    with m.at((-.335, y0, .100)):
        m.lathe([(.046, .012), (.070, .010), (.082, .030), (.080, .052), (.068, .062), (.056, .052), (.040, .026), (0, .018)], '#6f5838', CLOTH, 11, **O)
        for i in range(14): a = r.uniform(0, TAU); s = r.uniform(.7, 1.5); q = np.linspace(a, a + s, 5); R = .076 + .010 * np.sin(q * 3 + i); m.tube(np.stack([R * np.cos(q), .020 + .040 * r.random() + .012 * np.sin(q * 2 + i), R * np.sin(q)], 1), [.0012, .0020, .0020, .0018, .0010], tint('#8a6d45', r, .6, 1.3), CLOTH, 3, **O)
        for a, L in ((-.6, .07), (1.9, .06)): m.tube([(.074 * C(a), .05, .074 * Sn(a)), (.110 * C(a), .066, .110 * Sn(a)), ((.08 + L) * C(a), .060, (.08 + L) * Sn(a))], [.0019, .0016, .0008], '#7a6040', CLOTH, 3, **O)
    # an ammonite
    with m.at((-.150, y0 + .064, .072), pitch=-14, yaw=8):
        t = np.linspace(0, 1, 41); a = t * TAU * 2.6; R = .0065 * np.exp(1.95 * t); m.tube(np.stack([R * 1.02 * np.cos(a), R * 1.02 * np.sin(a), 0 * a], 1), R * .335 * (1 + .10 * (np.arange(41) % 2)), '#a08a6a', STONE, 6, flat=1.0, **O)
    # a scallop, propped
    with m.at((-.010, y0 + .002, .070), pitch=-20):
        n = 22; f = lambda u, v: (lambda a, q: np.stack([np.sin(a) * q * .064, .006 + np.cos(a) * q * .078, .016 * np.sin(np.clip(q, 0, 1) * math.pi * .62) + .0030 * np.where(np.round(u * n) % 2 == 0, 1, -1) * q], -1))((.5 - u) * 2.5, v * (1 - .04 * np.abs(np.sin((u - .5) * 13 * math.pi)))); m.grid(f, n, 4, lambda V: mix('#e8d6bd', '#b8685a', (np.clip(.5 + .5 * np.sin(V[..., 1] * 210), 0, 1) * .6)[..., None]), PLAIN, True, **O); flatcut(m, [(-.024, .0), (.024, .0), (.020, .016), (-.020, .016)], .006, '#d9bfa2', PLAIN)
    # feathers in a jar
    with m.at((.135, y0, .100)):
        m.lathe([(.030, 0), (.034, .006), (.034, .070), (.027, .084), (.029, .092), (.026, .092)], '#8fa7a0', GLASS, 14, **O)
        for i, (a, q, L, c) in enumerate(((.4, .20, .24, '#7b8f9c'), (2.2, .16, .21, '#6a6660'), (4.4, .24, .19, '#8a5a34'))):
            d = norm(np.array((C(a) * q, 1, Sn(a) * q * .4))); s = norm(np.cross(d, (Sn(i), 0.1, C(i)))); o = -d * (0, 0, 0) + (-.016 * C(a), .003, -.012 * Sn(a)); k = np.array([.0, .42, .52, .70, .88, 1.0]); wd = np.array([.0009, .0012, .012, .016, .012, .001]); mid = o + d * (k * L)[:, None] + s * (.10 * L * k ** 2)[:, None]; m.grid(lambda u, v: mid[np.round(u * 5).astype(int)] + s * ((v - .5) * 2 * wd[np.round(u * 5).astype(int)])[..., None], 5, 2, lambda V, c=c: rgb(c) * (.75 + .4 * np.clip((V[..., 1:2]) / .2, 0, 1)), CLOTH, True, **O)
    # snail shells in a row, small to large, and a gap
    for i, R in enumerate((.011, .014, .0, .021)):
        if not R: continue
        x = .220 + i * .038; t = np.linspace(0, 1, 16); a = -.9 + t * TAU * 1.9; q = R * .62 * (1 - .92 * t); z_ = .100 + R * (.10 + .75 * t); yy = y0 + R * 1.0; m.tube(np.stack([x + q * np.cos(a), yy + q * np.sin(a), z_], 1), np.maximum(R * .46 * (1 - .80 * t), .0008), tint(('#c9a878', '#a8835a', '#d9c9a4')[i % 3], r, .85, 1.1), PLAIN, 5, **O)          # lying on their sides, whorl outward
    # an egg, blown, on sheep's wool; and a fir cone
    m.ball(.030, '#d9d2c0', CLOTH, (.400, y0 + .010, .105), .5, 10, 5, **O); m.ball(.0165, '#a9c4c0', PLAIN, (.400, y0 + .032, .105), 1.0, 10, 7, **O)
    # its labels, stood along the front lip
    for i, x in enumerate((-.335, -.150, -.010, .135, .277, .400)):
        w = .062; fell = i == 3
        with m.at((x + .004 * i % 3, y0 + .0145, D + .0012), roll=r.normal(0, 2.5) - 14 * fell): m.box((w, .026, .0016), tint('#e8dfc6', r, .90, 1.0), CLOTH, 0, pos=(0, -.012, .0008), **O); [stroke(m, [(-w * .38, y), (-w * .1, y + .002), (w * (.36 - .2 * r.random()), y)], .0028, .0032, '#5a5a78', 3) for y in (-.007, -.017)]
    pr.silt(m, -W / 2 + .01, .004, W / 2 - .01, D - .012, r, .012, 'b', 9, .30); pr.weather(m, j, .25)


def geometry(m, r):
    """The big instruments for drawing on the blackboard: a set-square, a half circle for angles, and compasses that hold a stick of chalk. The metre rule has its own nail."""
    j = len(m.P); y = .0; plank(m, (.98, .066, .018), OAK, (0, .0, .009), r, .004, .2, nails=((-.94, 0), (.94, 0)), **O); z = .034
    def pin(x): m.tube([(x, -.004, .010), (x, .002, .062)], [.0062, .0048], WOODL, WOOD, 7, **O)
    # the set-square hangs by its hole
    x = -.285; pin(x); a, b, w = .56, .33, .046; A, B, C0 = np.array((0., 0.)), np.array((0., -a)), np.array((b, -a)); c = tint('#cfa467', r)
    with m.at((x - .026, .052, z), roll=1.8):
        inner = np.array([(w, -w * 2.55), (w, -a + w), (b - w * 1.62, -a + w)]); o = np.array([(0, 0), (0, -a), (b, -a)])
        T = lambda q, zz: np.concatenate([q, np.full((len(q), 1), zz)], 1); O3, I3 = o, inner; P, N = [], []
        for zz, s in ((.007, 1), (0, -1)):
            for i in range(3): k = (i + 1) % 3; q = [(*O3[i], zz), (*O3[k], zz), (*I3[k], zz), (*I3[i], zz)]; P += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]; N += [[(0, 0, s)] * 3] * 2
        for ring, s in ((O3, 1), (I3, -1)):
            for i in range(3): k = (i + 1) % 3; e = ring[k] - ring[i]; n = s * np.array((e[1], -e[0], 0)) / np.linalg.norm(e); q = [(*ring[i], 0), (*ring[k], 0), (*ring[k], .007), (*ring[i], .007)]; P += [[q[0], q[1], q[2]], [q[0], q[2], q[3]]]; N += [[n] * 3] * 2
        m.tris(P, N, c, WOOD, **O); disc(m, .026, -.048, .0085, .0090, '#2a1c10', 10)
        for i in range(24): L = .016 if i % 5 == 0 else .009; m.quad((0, -.06 - i * .02, .0088), (L, -.06 - i * .02, .0088), (L, -.0585 - i * .02, .0088), (0, -.0585 - i * .02, .0088), '#3a2a1a', PLAIN, (0, 0, 1), **O)
        for p in ((.018, -a + .022), (b - .055, -a + .020)): nail(m, (*p, .007), 2, 1, .0055, BRASS)
    # the half circle, by the hole in its middle
    x = .115; pin(x); R = .185; q = np.linspace(0, math.pi, 21)
    with m.at((x, -.006, z), roll=-2.5):
        E = [(R * C(t), -R * Sn(t)) for t in -q[::-1] + math.pi][::1]; E = [(R * C(math.pi + t), .020 + R * Sn(math.pi + t)) for t in q]; I = [(.62 * R * C(math.pi + t), .0 - .016 + .62 * R * Sn(math.pi + t)) for t in q]; flatcut(m, [*E, (R, .045), (-R, .045)][:21] + [(R, .048), (-R, .048)], .006, tint('#c4935a', r), back=True)
        for i in range(19): t = math.pi + i * math.pi / 18; r0 = R - (.030 if i % 3 == 0 else .018); d, n = np.array((C(t), Sn(t))), np.array((-Sn(t), C(t))) * .0009; m.quad(*[(*(p + (0, .020)), .0078) for p in (d * r0 - n, d * (R - .003) - n, d * (R - .003) + n, d * r0 + n)], '#3a2a1a', PLAIN, (0, 0, 1), **O)
        flatcut(m, [(.105 * C(math.pi + t), -.010 + .105 * Sn(math.pi + t)) for t in q[::2]], .0008, '#8a6338', PLAIN, z=.0068); disc(m, 0, .012, .0080, .0084, '#2a1c10', 9)
    # compasses
    x = .390; pin(x)
    with m.at((x, -.012, z + .004)):
        with m.at((0, .010, 0)): m.lathe([(0, -.012), (.016, -.012), (.016, .012), (0, .012)], BRASS, METAL, 10, **O); s_ = pr.local(m, -1); R0, t0 = m.stack[-1]; m.P[-1] = (s_[..., [0, 2, 1]] * (1, 1, 1)) @ R0.T + t0; m.N[-1] = (m.N[-1] @ R0)[..., [0, 2, 1]] @ R0.T
        for s, L in ((-1, .43), (1, .40)):
            d = np.array((s * Sn(.155), -C(.155), 0)); o = np.array((s * .004, .004, -s * .004)); beam(m, tuple(o), tuple(o + d * L), .020, .013, tint('#b98a52', r), r, .003)
            if s < 0: m.tube([o + d * (L - .002), o + d * (L + .040)], [.0032, .0008], IRONL, METAL, 6, **O)
            else: m.lathe([(.0090, 0), (.0090, .034), (.0070, .036)], BRASS, METAL, 9, **O); s_ = pr.local(m, -1); ax = -d; sx = norm(np.cross(ax, (0, 0, 1.))); M = np.stack([sx, ax, np.cross(sx, ax)], 1); m.P[-1] = (s_ @ M.T + o + d * (L + .020)) @ R0.T + t0; m.N[-1] = ((m.N[-1] @ R0) @ M.T) @ R0.T; m.tube([o + d * (L + .015), o + d * (L + .046)], [.0062, .0055], '#e8e2d2', PLAIN, 7, **O)
        m.tube(np.stack([.150 * np.sin(np.linspace(-.17, .17, 7)) * 1.0, -.150 * np.cos(np.linspace(-.17, .17, 7)), 0 * np.arange(7) + .0085], 1), .0022, BRASS, METAL, 4, **O)
    pr.weather(m, j, .22)


# --------------------------------------------------------- the blue house ---
def pans(m, r, W=1.14):
    """By the stove, on an iron rail: the big pan, black outside and scoured in, the enamel colander, the ladle, and the copper fish that only came down for birthdays. The small pan's hook is empty."""
    j = len(m.P); z = .062; m.tube([(-W / 2, 0, z), (0, -.002, z), (W / 2, 0, z)], .0070, IRONB, METAL, 7, **O)
    for s in (-1, 1): x = s * (W / 2 - .03); m.tube([(x, .0, -.004), (x, .0, .030), (x, .0, z + .002)], [.0085, .0075, .0075], IRONB, METAL, 6, **O); m.tube([(x + s * .028, 0, z), (x + s * .036, 0, z), (x + s * .048, 0, z)], [.0070, .0135, .004], IRONB, METAL, 7, **O); disc(m, x, 0, .021, .007, IRONB, 9, METAL)
    def S_(x): m.tube([(x, -.004, z - .012), (x, .0105, z - .008), (x, .0105, z + .008), (x, -.010, z + .013), (x, -.036, z + .004), (x, -.046, z + .008), (x, -.044, z + .020), (x, -.034, z + .024)], .0026, IRONL, METAL, 3, **O)
    X = (-.40, -.105, .080, .305, .490); [S_(x) for x in X]; hang = -.0425
    def bowl(prof, c, seg, kind=METAL, flip=None): m.lathe(prof, c, kind, seg, arc=359.99, flip=flip, **O)
    # the frying pan, its back to the room
    with m.at((X[0], hang, z + .012), roll=1.5):
        strap(m, [(0, -.010, .002), (0, -.09, .000), (0, -.165, -.004), (0, -.205, -.014)], [.022, .019, .026, .036], (1, 0, 0), IRONB, .0055, METAL, 2); m.tube(loop(.0085, 8, 'xy', (0, -.001, .002)), .0030, IRONB, METAL, 4, **O)
        with m.at((0, -.330, -.042), pitch=90): bowl([(.1450, .0), (.1470, .002), (.1470, .004), (.118, .040), (.112, .0435), (0, .0435)], '#ffffff', 18, flip=False); q = pr.local(m, -1); rr = np.hypot(q[..., 0], q[..., 2]); m.C[-1] = mix('#26221f', '#4a423b', np.clip(.9 * noise(q * 30) + .6 * (rr / .147) ** 6 - .2, 0, 1)[..., None])
        [disc(m, a, -.188, .0050, .0012, IRONL, 6, METAL) for a in (-.009, .009)]
    # ladle
    with m.at((X[2], hang, z + .012), roll=-2): strap(m, [(0, .016, -.006), (0, .013, .006), (0, -.004, .009), (0, -.10, .001), (0, -.225, -.001), (0, -.262, .004)], [.008, .010, .011, .009, .010, .020], (1, 0, 0), '#8d9092', .0032, METAL, 2)
    with m.at((X[2] + .0095, hang - .272, z + .030), pitch=62): bowl([(.0005, -.030), (.022, -.026), (.038, -.012), (.043, .004)], '#8d9092', 14); bowl([(.043, .004), (.036, -.011), (.020, -.024), (0, -.028)], '#a5a8a8', 14, flip=False)
    # the colander, its holes in a star
    with m.at((X[3], hang, z + .010), roll=-3):
        m.tube([(-.024, -.032, -.031), (-.018, -.008, -.018), (-.006, .0035, .000), (.006, .0035, .000), (.018, -.008, -.018), (.024, -.032, -.031)], .0032, '#33476a', METAL, 4, **O); m.tube([(-.020, -.262, -.032), (-.018, -.284, -.026), (0, -.293, -.022), (.018, -.284, -.026), (.020, -.262, -.032)], .0034, '#33476a', METAL, 4, **O)
        with m.at((0, -.146, -.030), pitch=90): bowl([(0, .092), (.052, .090), (.086, .070), (.108, .034), (.116, .004), (.121, .002), (.121, -.002), (.115, -.002)][::-1], '#ffffff', 18, PLAIN, False); q = pr.local(m, -1); rr = np.hypot(q[..., 0], q[..., 2]); m.C[-1] = np.where((rr > .1165)[..., None], rgb('#33476a'), rgb('#e9e4d4') * (.93 + .1 * noise(q * 20))[..., None])
        front = lambda rr: -.030 + np.interp(rr, [0, .052, .086, .108], [.092, .090, .070, .034]) + .0016
        for q in range(8):                                   # eight rays
            for rr in (.018, .034, .050) if q % 2 == 0 else (.028, .046): a = q * TAU / 8 + .2; disc(m, rr * C(a), -.146 + rr * Sn(a), .0036, float(front(rr)), '#2b2622', 5)
        disc(m, .040, -.128, .0125, float(front(.055)) + .0010, '#4a3a30', 6, METAL, .7)          # a chip
    # the copper fish
    with m.at((X[4], hang, z + .004), roll=-74):
        t = np.array([0, .05, .14, .28, .45, .62, .76, .86, .93, 1.0]); hh = np.array([.004, .024, .046, .061, .060, .044, .024, .018, .040, .060]); L = .235; bow = lambda q: .030 * np.sin(q * math.pi)
        f = lambda u, v: (lambda T, w, k: np.stack([.010 + T * L, k * w - bow(T) + .006, .004 + .034 * np.sqrt(np.clip(1 - np.abs(k) ** 2.2, 0, 1)) * np.interp(T, [0, .1, .4, .8, 1], [.3, .9, 1, .5, .35]) + .0035 * np.sin(T * 60) * np.cos(k * 14) * (T > .22) * (T < .80) * (np.abs(k) < .9)], -1))(u, np.interp(u, t, hh), v * 2 - 1); m.grid(f, 20, 8, lambda V: mix('#8a4626', '#d98d58', np.clip(.35 + 11 * (V[..., 2:] - z - .02) + .35 * noise(V * 26)[..., None], 0, 1)), METAL, **O)
        e = f(np.array([[.105]]), np.array([[.62]]))[0, 0]; disc(m, e[0], e[1], .0065, e[2] + .0022, '#5e2d18', 8, METAL); stroke(m, [(.046, .030), (.054, -.008), (.046, -.046)], .0040, .0405, '#6f3820'); m.tube(loop(.0085, 8, 'xy', (.0, .006, .006)), .0024, '#8a4626', METAL, 4, **O); R0, t0 = m.stack[-1]
    pr.weather(m, j, .22)


def sampler(m, r, w=.40, h=.50):
    """Mary's sampler. The house, the two trees, and the row of water she had started on; the needle is still in it."""
    j = len(m.P); pr.frame(m, w, h, WALNUT, .030, .026, 'plain'); z = .010; q0 = .0063; nx, ny = int(w / q0) - 2, int(h / q0) - 2; m.grid(lambda u, v: np.stack([(u - .5) * w, (v - .5) * h, z + 0 * u], -1), 4, 5, lambda V: rgb('#e3d8bc') * (.84 + .22 * noise(V * 12))[..., None], CLOTH, **O)
    g = {}; red, blue, green, brown, gold = '#a8432f', '#3f5f86', '#5b7a45', '#6f4a30', '#c89a3e'
    def put(x, y, c): g[(x, y)] = c
    def art(rows, x0, y0, key):
        for i, row in enumerate(rows):
            for k, ch in enumerate(row):
                if ch in key: put(x0 + k, y0 - i, key[ch])
    F = dict(A='.#. #.# ### #.# #.#', B='##. #.# ##. #.# ##.', C='.## #.. #.. #.. .##', D='##. #.# #.# #.# ##.', E='### #.. ##. #.. ###', F='### #.. ##. #.. #..', G='.## #.. #.# #.# .##', H='#.# #.# ### #.# #.#', I='### .#. .#. .#. ###', J='..# ..# ..# #.# .#.', K='#.# #.# ##. #.# #.#', L='#.. #.. #.. #.. ###', M='#...# ##.## #.#.# #...# #...#', R='##. #.# ##. #.# #.#', Y='#.# #.# .#. .#. .#.')
    def line(t, y, c, x=None, gap=1):
        W = sum(len(F[a].split()[0]) + gap for a in t) - gap; x = -W // 2 if x is None else x
        for a in t: art(F[a].split(), x, y, {'#': c}); x += len(F[a].split()[0]) + gap
    line('ABCDEF', 35, red, gap=3); line('GHIJKL', 27, blue, gap=3)
    for x in range(-26, 27): put(x, 19 + (abs(x) % 4 == 2) - (abs(x) % 4 == 0) * 1, (green, gold)[abs(x) % 4 == 2])
    art(['.....gg.....'.replace('g', 'r'), '....rrrr..c.', '...rrrrrr.c.', '..rrrrrrrrc.', '.rrrrrrrrrr.', 'rrrrrrrrrrrr', '.b........b.', '.b.ww..ww.b.', '.b.ww..ww.b.', '.b........b.', '.b...dd...b.', '.b...dd...b.', '.bbbbddbbbb.'], -6, 13, dict(r=red, b=blue, c=brown, w=gold, d=brown))
    for s in (-17, 12): art(['..g..', '.ggg.', '.ggg.', 'ggggg', 'ggggg', '.ggg.', '..t..', '..t..'], s, 8, dict(g=green, t=brown))
    for x in range(-24, 25): put(x, 0, green)
    for k, y in enumerate((-4, -7, -10)):                    # the water: three rows of waves, the last one not finished
        for x in range(-25, 26 if k < 2 else -3): put(x, y + (1 if (x + k * 2) % 6 in (1, 2) else 0 if (x + k * 2) % 6 in (0, 3) else -1), blue)
    line('MARY', -21, red, gap=2)
    P = []; Cc = []
    for (x, y), c in g.items(): a = q0 * .45; X, Y = x * q0, y * q0; P += [[(X - a, Y - a, z + .0016), (X + a, Y - a, z + .0016), (X + a, Y + a, z + .0016)], [(X - a, Y - a, z + .0016), (X + a, Y + a, z + .0016), (X - a, Y + a, z + .0016)]]; Cc += [tint(c, r, .82, 1.15)] * 2
    m.tris(P, np.tile((0., 0., 1.), (len(P), 3, 1)), np.repeat(np.array(Cc)[:, None], 3, 1), CLOTH, **O)
    x, y = -3 * q0, -10 * q0; m.tube([(x, y, z + .001), (x + .020, y - .012, z + .007), (x + .040, y - .006, z + .006), (x + .055, y - .028, z + .005)], .0007, blue, CLOTH, 3, **O); m.tube([(x + .052, y - .024, z + .004), (x + .070, y - .052, z + .006)], [.0009, .0004], '#c9ccd0', METAL, 4, **O)
    m.tube([(-.10, h / 2 + .03, .006), (0, h / 2 + .085, .010), (.10, h / 2 + .03, .006)], .0014, ROPE, LAID, 3, **O); nail(m, (0, h / 2 + .084, .006), 2, 1, .0050, BRASS); pr.weather(m, j, .12)


def horse(m, r):
    """The rocking horse: boards and a rope tail, by somebody's father. The paint is gone where the knees went. One ear is gone as well."""
    j = len(m.P); grey = '#c9c6bb'; w = .100
    # rockers
    a = np.radians(np.linspace(-116, -64, 10)); R = 1.02; arc_ = [(R * C(t), R * Sn(t) + R) for t in a]; red = '#a3402c'
    for s in (-1, 1):
        with m.at((0, .004, s * .135)): E = arc_ + [(x * .94, y + .058 + .018 * (abs(x) > .40)) for x, y in arc_[::-1]]; sawn(m, E, .026, red, PAINT, .005)
    for x in (-.24, .24): m.box((.050, .018, .33), red, PAINT, .005, pos=(x, .085, 0), fine=True, **O)
    # legs: boards that lean out, let into the body
    leg = lambda sg: [(-.034, .0), (.026, .0), (.030, .04), (.022, .16), (.052, .33), (-.048, .33), (-.026, .16), (-.028, .05)] if sg > 0 else [(-.030, .0), (.030, .0), (.028, .05), (.020, .15), (.060, .33), (-.052, .33), (-.022, .19), (-.034, .06)]
    for s in (-1, 1):
        for x, sg, tl in ((-.225, -1, 7), (.215, 1, -7)):
            with m.at((x, .082, s * .110), roll=tl), m.at(pitch=-s * 9): sawn(m, leg(sg), .028, grey, PAINT, .005); m.box((.066, .036, .034), '#4a4038', PAINT, .005, pos=(-.002, .020, 0), fine=True, **O)
    # the body: a log, rounded; the neck and head a thick board
    x = np.array([-.337, -.330, -.27, -.15, .0, .14, .25, .305, .314]); hh = np.array([.0005, .055, .088, .092, .084, .092, .090, .056, .0005]); cy = np.array([.445, .445, .442, .438, .434, .438, .446, .452, .452]); t = np.linspace(0, TAU, 13)
    V = [[(X, y + q * C(b) * 1.0, q * .92 * Sn(b)) for b in t] for X, y, q in zip(x, cy, hh)]; skin(m, V, grey, PAINT, 40)
    head = [(.140, .470), (.285, .440), (.330, .500), (.350, .590), (.372, .655), (.420, .640), (.470, .598), (.505, .600), (.520, .630), (.505, .668), (.448, .722), (.405, .765), (.372, .790), (.345, .782), (.290, .742), (.235, .660), (.195, .560)]
    sawn(m, head, .062, grey, PAINT, .012)
    for s in (-1, 1):
        with m.at((.368, .775, s * .020), roll=-14, pitch=s * 12):
            if s > 0: m.lathe([(.017, 0), (.014, .030), (.0, .064)], grey, PAINT, 5, **O)
            else: m.lathe([(.013, 0), (.009, .006), (0, .008)], '#b58a58', WOOD, 6, **O)
        z = s * .0325
        with m.at((.418, .703, z), yaw=0 if s > 0 else 180): disc(m, 0, 0, .0125, .0004, '#2a221c', 9); disc(m, .003 * s, .004, .0038, .0022, '#f0ead8', 5)
        with m.at((.502, .632, z), yaw=0 if s > 0 else 180): disc(m, 0, 0, .0060, .0004, '#5a3a30', 6)
        with m.at((0, 0, z), yaw=0 if s > 0 else 180): stroke(m, [(s * .512, .612), (s * .484, .620), (s * .462, .632)], .0045, .0006, '#5a3a30'); strap(m, [(s * .490, .598, .0030), (s * .462, .648, .0030), (s * .450, .716, .0030)], .013, (1, .4, 0), '#7a3a2a', .0030, CLOTH, 2); strap(m, [(s * .455, .690, .0050), (s * .385, .672, .0045), (s * .330, .655, .0050)], .012, (.2, 1, 0), '#7a3a2a', .0030, CLOTH, 2)
    # mane and tail: unlaid rope
    for i in range(26):
        t_ = i / 25; o = np.array([.352 - .165 * t_, .792 - .235 * t_ ** 1.2, 0.]); o = o + (-.004, .002, 0); s = -1 if i % 3 == 0 else 1; L = r.uniform(.085, .13); m.tube([o + (.012, -.012, 0), o + (-.006, .010, s * .014), o + (-.012, -.020, s * .040), o + (-.010 + r.normal(0, .01), -L, s * .043)], [.0105, .0125, .0110, .0035], tint('#8a6d45', r, .72, 1.08), CLOTH, 4, **O)
    for i in range(8): a_ = i * .785; m.tube([(-.325, .472, 0), (-.372, .478 + .006 * C(a_), .010 * Sn(a_)), (-.412, .40, .020 * Sn(a_)), (-.405 + .018 * C(a_), .255 + r.uniform(-.03, .03), .026 * Sn(a_))], [.0120, .0150, .0130, .0040], tint('#8a6d45', r, .6, 1.2), CLOTH, 3, **O)
    # the saddle: a bit of carpet, nailed, and a turned handle through the neck
    f = lambda u, v: (lambda b, X: np.stack([X, np.interp(X, x, cy) + (np.interp(X, x, hh) + .006) * np.cos(b), (np.interp(X, x, hh) + .006) * .93 * np.sin(b)], -1))((v - .5) * 2.6, -.115 + .21 * u); m.grid(f, 3, 10, lambda V: rgb('#7c3b33') * (.8 + .4 * noise(V * 40))[..., None], CLOTH, True, **O)
    m.tube([(.268, .655, -.120), (.268, .655, 0), (.268, .655, .120)], [.0125, .0140, .0125], '#a9743f', WOOD, 8, **O)
    pr.weather(m, j, .30); m.box((.86, .60, .30), OAK, WOOD, 0, pos=(.02, .30, 0)); pr.drop(m, .05)


def rods(m, r, L=2.30, X0=-.90):
    """His rods, up out of everyone's way, and the net. The line is still on the reel. The lake was never this far from the house before."""
    j = len(m.P)
    for x in (-.70, .62):
        with m.at((x, 0, 0), yaw=-90): flat_ = [(.0, -.105), (.018, -.105), (.040, -.060), (.092, -.056), (.112, -.030), (.104, -.026), (.086, -.040), (.066, -.040), (.052, -.024), (.050, .028), (.092, .032), (.112, .058), (.104, .062), (.086, .048), (.064, .048), (.046, .066), (.024, .100), (0, .105)]; sawn(m, flat_, .024, OAK, WOOD, .003)
    def rod_(y, z, s, c, L, x0, line=True):
        q = np.linspace(0, 1, 9); x = x0 + s * (q * L); m.tube(np.stack([x, y + .004 - .010 * q ** 2 - .030 * np.clip(q - .8, 0, 1) ** 1.5, z + 0 * q], 1), .0100 * (1 - q) ** .8 + .0016, c, WOOD, 6, **O); at = lambda k: np.array((x0 + s * k * L, y + .004 - .010 * k * k - .030 * max(k - .8, 0) ** 1.5, z))
        a, b = at(-.0), at(.125); m.tube([a - (s * .008, 0, 0), a, (a + b) / 2, b, b + (s * .010, 0, 0)], [.006, .0165, .0150, .0165, .0100], '#c49a6c', CLOTH, 9, **O); [m.tube([at(k) - (s * .012, 0, 0), at(k) + (s * .012, 0, 0)], .0100 * (1 - k) ** .8 + .0040, BRASS, METAL, 6, **O) for k in (.36, .70)]
        for k in (.24, .38, .54, .70, .86, .985) if line else (.36, .70, .985): g = .0095 * (1.1 - .6 * k); m.tube(loop(g, 6, 'yz', tuple(at(k) - (0, g + .010 * (1 - k) + .001, 0))), .0011, IRONL, METAL, 3, **O)
        return at
    at = rod_(.052, .075, 1, '#7a4a28', L, -L / 2 + .02); at2 = rod_(-.0355, .075, 1, '#a8743c', L * .86, -L / 2 + .16, False)
    o = at(.155) + (0, -.040, 0)                             # the reel, under the butt of the top one
    with m.at(tuple(o), pitch=90): m.lathe([(0, -.014), (.031, -.014), (.031, -.011), (.014, -.010), (.014, .010), (.031, .011), (.031, .014), (0, .014)], BRASS, METAL, 14, arc=359.99, **O); m.lathe([(.022, -.0098), (.022, .0098)], '#d9cfb0', LAID, 10, **O); m.lathe([(.0045, .014), (.0045, .030), (0, .031)], '#3a2a20', WOOD, 6, **O); m.P[-1] = m.P[-1] + m.stack[-1][0] @ np.array((.020, 0, .008))
    m.box((.060, .006, .010), BRASS, METAL, .001, pos=tuple(o + (0, .033, 0)), **O); m.tube([at(.24) - (0, .017, 0), o + (.02, .010, 0)], .0006, '#d9cfb0', CLOTH, 3, **O); m.tube(np.stack([at(k) - (0, .0175 - .011 * k, 0) for k in (.24, .38, .54, .70, .86, .985)]), .0006, '#d9cfb0', CLOTH, 3, **O)
    t = at(.985); m.tube([t - (0, .010, 0), t + (-.004, -.10, .004), t + (.004, -.215, .002)], .0007, '#d9cfb0', CLOTH, 3, **O); m.ball(.0145, '#b0402f', PAINT, tuple(t + (.004, -.225, .002)), 1.2, 8, 6, **O); q = pr.local(m, -1); m.C[-1] = np.where((q[..., 1:2] > t[1] - .225), rgb('#b0402f'), rgb('#ece4d0')); m.tube([t + (.004, -.24, .002), t + (.004, -.262, .002)], [.0018, .0010], '#5a3a26', WOOD, 4, **O)          # a float
    # the landing net, hung on a nail by its hoop
    hook(m, X0, -.130, .034, .020)
    with m.at((X0, -.105, .036), roll=2):
        a = np.linspace(-math.pi / 2 + .22, 1.5 * math.pi - .22, 19); hoop = np.stack([.135 * np.cos(a), -.175 + .165 * np.sin(a) * -1 * -1, 0 * a], 1); hoop[:, 1] -= .006; m.tube(hoop, .0060, '#a8743c', WOOD, 6, **O); m.tube([(0, -.325, 0), (0, -.36, 0), (0, -.49, 0), (0, -.56, 0), (0, -.575, 0)], [.0120, .0135, .0115, .0150, .008], '#7a4a28', WOOD, 8, **O); [m.tube([hoop[i], (hoop[i][0] * .4, -.332, 0), (0, -.350, 0)], .0058, '#a8743c', WOOD, 5, **O) for i in (0, -1)]
        # the bag: a net of flat threads, sagging down behind and below the hoop
        nu, nv = 13, 5; V = np.array([[(.133 * C(b) * (1 - .75 * v ** 2), -.181 + .163 * Sn(b) * (1 - .75 * v ** 2) - .19 * v ** 1.3, .004 + .020 * math.sin(v * math.pi)) for v in np.linspace(0, 1, nv + 1)] for b in np.linspace(0, TAU, nu + 1)]); P = []
        for i in range(nu):
            for k in range(nv):
                for a_, b_ in ((V[i, k], V[i + 1, k + 1]), (V[i + 1, k], V[i, k + 1])): d = b_ - a_; n = norm(np.array((-d[1], d[0], 0)) + 1e-9) * .0011; P += [[a_ - n, b_ - n, b_ + n], [a_ - n, b_ + n, a_ + n]]
        P = np.array(P); g = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0])[:, 2]; P[g < 0] = P[g < 0][:, ::-1]; m.tris(P, np.tile((0., 0., 1.), (len(P), 3, 1)), '#6b6248', CLOTH, **O)
    pr.weather(m, j, .2)


def calendar(m, r, w=.30, h=.46):
    """The days crossed off, one a night, up to the last night. The ring around the one after is in a child's crayon."""
    j = len(m.P); s_ = r.uniform(0, 9); m.box((w + .016, .020, .014), '#8a2f28', CLOTH, .003, pos=(0, .0, .009), fine=True, **O); m.tube([(-.05, .008, .010), (0, .042, .010), (.05, .008, .010)], .0014, ROPE, LAID, 3, **O); nail(m, (0, .040, .006), 2, 1, .0050, BRASS); z = .013
    for i in range(3): m.quad((-w / 2 + .002 * i, -h + .004 * i, z - .0050 + .0016 * i), (w / 2 - .001 * i, -h + .003 * i, z - .0050 + .0016 * i), (w / 2, -.008, z - .0050 + .0016 * i), (-w / 2, -.008, z - .0050 + .0016 * i), tint('#ddd3b8', r, .85, .95), CLOTH, (0, 0, 1), **O)
    curl = lambda x, y: z + .030 * np.clip((x / w + .5), 0, 1) ** 3 * np.clip((-y - .30) / .16, 0, 1) ** 2; pt = lambda x, y, dz=0.0: (x, y, float(curl(x, y)) + dz)
    m.grid(lambda u, v: (lambda x, y: np.stack([x, y, curl(x, y)], -1))((u - .5) * w, -h + v * (h - .008)), 6, 8, lambda V: rgb('#ebe3cc') * (.92 + .10 * fbm(V * 14 + s_, 2))[..., None], CLOTH, **O); m.grid(lambda u, v: (lambda x, y: np.stack([x, y, curl(x, y) - .0010], -1))((.5 - u) * w, -h + v * .20), 6, 4, '#cfc6ac', CLOTH, **O)
    # the picture: the lake, a boat, and the hill behind
    x0, x1, yb, yt = -w / 2 + .018, w / 2 - .018, -.200, -.024; zz = z + .0016; P = lambda pts, c, k=1: m.tris([[(*pts[0], z + .0016 * k), (*pts[i], z + .0016 * k), (*pts[i + 1], z + .0016 * k)] for i in range(1, len(pts) - 1)], np.tile((0., 0., 1.), (len(pts) - 2, 3, 1)), c, PLAIN, **O)
    P([(x0, -.112), (x1, -.112), (x1, yt), (x0, yt)], '#e2c79a'); P([(x0, yb), (x1, yb), (x1, -.112), (x0, -.112)], '#6f94a0'); P([(x0, -.112), (.0, -.112), (-.030, -.078), (-.066, -.060), (-.100, -.066), (x0, -.080)], '#7f8a5a', 2); P([(-.03, -.112), (x1, -.112), (x1, -.070), (.090, -.062), (.045, -.080)], '#97976a', 2); disc(m, .078, -.048, .0115, z + .0022, '#d98a4a', 10)
    P([(-.034, -.150), (-.022, -.164), (.030, -.164), (.044, -.148)], '#8a3a2a', 2); P([(.001, -.146), (.038, -.144), (.001, -.080)], '#f0e8d4', 2); P([(-.003, -.146), (-.003, -.092), (-.026, -.144)], '#e4d6b6', 2); [P([(a, y), (a + .036, y - .001), (a + .034, y - .0036), (a + .002, y - .0030)], '#a9c0c0', 2) for a, y in ((-.10, -.140), (.062, -.158), (-.080, -.180), (.020, -.186))]
    words(m, 'OCTOBER', 0, -.232, .0185, '#8a2f28', z + .0016, .22, 1.1)
    cw, ch = (w - .036) / 7, .040; gx = lambda k: -w / 2 + .018 + k * cw; gy = lambda k: -.246 - k * ch
    def line(a, b, w_, c, dz): a, b = np.array(a), np.array(b); q = np.linspace(0, 1, 5 if c == '#9a8f78' else 3)[:, None]; e = a + (b - a) * q; d = norm(b - a); n = np.array((-d[1], d[0])) * w_ / 2; [m.quad(pt(*(e[i] - n), dz), pt(*(e[i + 1] - n), dz), pt(*(e[i + 1] + n), dz), pt(*(e[i] + n), dz), c, PLAIN, (0, 0, 1), **O) for i in range(len(e) - 1)]
    for k in range(8): line((gx(k), gy(5)), (gx(k), gy(0)), .0010, '#9a8f78', .0017)
    for k in range(6): line((gx(0), gy(k)), (gx(7), gy(k)), .0010, '#9a8f78', .0017)
    for d in range(17):                                      # the first is a Tuesday
        c = d + 2; x, y = gx(c % 7) + cw / 2, gy(c // 7) - ch / 2; e = r.normal(0, .0016, 4); k = .0125; line((x - k + e[0], y - k * .9), (x + k + e[1], y + k * .9), .0017, '#3b3a4a', .0024); line((x - k, y + k * .9 + e[2]), (x + k, y - k * .9 + e[3]), .0017, '#3b3a4a', .0032)
    c = 17 + 2; x, y = gx(c % 7) + cw / 2, gy(c // 7) - ch / 2; q = np.linspace(0, TAU * 1.12, 16); R_1 = .0165 + .0022 * np.sin(q * 1.7 + 1); m.tris([[pt(x + R_1[i] * C(q[i]) * a, y + R_1[i] * Sn(q[i]) * a, .0028) for i, a in t] for i0 in range(15) for t in (((i0, .87), (i0, 1.), (i0 + 1, 1.)), ((i0, .87), (i0 + 1, 1.), (i0 + 1, .87)))], np.tile((0., 0., 1.), (30, 3, 1)), '#c0452f', PLAIN, **O)
    m.tube([(.155, .0, .017), (.160, -.10, .020), (.152, -.19, .028)], .0009, ROPE, CLOTH, 3, **O); m.tube([(.152, -.180, .026), (.1525, -.190, .026), (.156, -.262, .026), (.157, -.276, .026)], [.0032, .0036, .0036, .0006], '#4a6a8a', PAINT, 5, **O)          # its pencil


def cage(m, r, up=.42):
    """The canary's. Somebody opened the door and put it on the sill first; then came back and hung the cage up again, because it was tidy."""
    m.tube([(0, .02, 0), (0, -.014, 0), (.006, -.024, .0), (0, -.034, 0)], .0030, IRONB, METAL, 5, **O); q = np.linspace(0, 1, 6); m.tube(np.stack([0 * q, -.030 - q * (up - .020), 0 * q], 1), .0022, IRONL, METAL, 4, **O)
    j = len(m.P); R, y0, y1 = .135, -up - .36, -up - .10; w = '#b9a26a'; n = 18
    m.tube(loop(.020, 9, 'xy', (0, -up - .036 + .0, 0)), .0028, BRASS, METAL, 4, **O); m.ball(.012, BRASS, METAL, (0, -up - .060, 0), .8, 7, 4, **O)
    m.lathe([(0, y0 - .030), (R + .004, y0 - .030), (R + .010, y0 - .026), (R + .010, y0 + .012), (R + .006, y0 + .014), (R + .004, y0 - .020), (0, y0 - .020)], '#4f7268', PAINT, 16, arc=359.99, **O)
    prof = [(R, y0 + .012), (R, y1), (R * .90, y1 + .034), (R * .62, y1 + .060), (.012, y1 + .042 + .030)]
    skip = (3, 4, 5)                                         # where the door is
    for i in range(n):
        a = i * TAU / n; P = [(q_ * C(a), y, q_ * Sn(a)) for q_, y in prof]
        if i in skip: P = [(R * C(a), y0 + .165, R * Sn(a)), *P[1:]]
        m.tube(P, .0013, w, METAL, 3, **O)
    for y in (y0 + .10, y1): m.tube(loop(R, 19, 'xz', (0, y, 0)) if y > y0 + .11 else [(R * C(a), y, R * Sn(a)) for a in np.linspace(5.6 * TAU / n, 2.4 * TAU / n + TAU, 17)], .0018, w, METAL, 3, **O)
    lo, hi = 2.5 * TAU / n, 5.5 * TAU / n; dy = (y0 + .030, y0 + .165); m.tube([(R * C(a), y, R * Sn(a)) for a, y in ((lo, dy[0] - .016), (lo, dy[1]), ((lo + hi) / 2, dy[1]), (hi, dy[1]), (hi, dy[0] - .016))], .0020, w, METAL, 4, **O)
    e = np.array((R * C(hi), 0, R * Sn(hi)))                  # and the door itself, swung right back on its two rings
    with m.at((e[0], 0, e[2]), yaw=-118):
        W = .118; m.tube([(0, dy[0], 0), (W, dy[0], 0), (W, dy[1], 0), (0, dy[1], 0), (0, dy[0], 0)], .0018, w, METAL, 4, **O); [m.tube([(x, dy[0], 0), (x, dy[1], 0)], .0011, w, METAL, 3, **O) for x in (.030, .059, .088)]
    m.tube([(-R, y0 + .106, .02), (R, y0 + .106, .02)], .0050, '#b58a58', WOOD, 6, **O); [m.tube([(s * .032, y1 + .0665, -.03), (s * .032, y0 + .200, -.03)], .0009, w, METAL, 3, **O) for s in (-1, 1)]; m.tube([(-.040, y0 + .200, -.03), (.040, y0 + .200, -.03)], .0045, '#b58a58', WOOD, 6, **O)
    m.lathe([(.024, 0), (.027, .030), (.024, .030), (.021, .004), (0, .004)], '#e6e0d0', PLAIN, 10, **O); m.P[-1] = m.P[-1] + m.stack[-1][0] @ np.array((R * .62, y0 - .019, -R * .45)); pr.silt(m, -.085, -.085, .085, .085, r, .010, 'b', 5, .4, y=y0 - .0185); m.tube([(-.05, y0 - .012, .05), (-.025, y0 - .010, .062), (0, y0 - .012, .066)], [.0004, .005, .0004], '#e8c23c', CLOTH, 3, **O)
    pr.rusty(m, j, .15, 30)


def kite(m, r, S=.56):
    """A kite too big for the drawer. It has a mend in one corner, and the tail is every rag in the house."""
    j = len(m.P); top, bot, wd, yc = .42, -.62, .40, .12; z = .050; c = ('#b0432f', '#e0b34a', '#e8dfc8', '#3f6f86')
    pts = dict(t=(0, top), b=(0, bot), l=(-wd, yc), r=(wd, yc)); o = (0, yc)
    for i, (a, b) in enumerate((('t', 'l'), ('r', 't'), ('l', 'b'), ('b', 'r'))):
        A, B = np.array(pts[a]), np.array(pts[b]); O_ = np.array(o)
        def f(u, v, A=A, B=B): p = O_ + (A - O_) * ((1 - u) * v)[..., None] + (B - O_) * (u * v)[..., None]; return np.concatenate([p, (z + .022 - .016 * v - .030 * v * np.sin(u * math.pi) * .6 + .004 * np.sin(u * 9 + i) * v)[..., None]], -1)
        m.grid(f, 6, 3, lambda V, i=i: rgb(c[i]) * (.86 + .2 * fbm(V * 9 + i, 2))[..., None], CLOTH, True, **O)
    m.tube([(0, top + .012, z), (0, yc, z + .0185), (0, bot - .012, z)], .0050, '#b58a58', WOOD, 5, **O); m.tube([(-wd - .012, yc, z), (0, yc, z + .012), (wd + .012, yc, z)], .0046, '#b58a58', WOOD, 5, **O)
    B = [(0, top), (-wd, yc), (0, bot), (wd, yc), (0, top)]; m.tube([(*q, z) for q in B], .0014, '#d9cfb0', CLOTH, 3, **O)
    q = [(.165, .080), (.255, .060), (.270, .115), (.180, .135)]; zq = z + .013; m.quad(*[(*p, zq) for p in q], '#7d6a8a', CLOTH, (0, 0, 1), **O); [stroke(m, [((q[i][0] * (1 - t) + q[(i + 1) % 4][0] * t) + e * n_[0], (q[i][1] * (1 - t) + q[(i + 1) % 4][1] * t) + e * n_[1]) for e in (-.008, .008)], .0026, zq + .0016, '#e8dfc8', 2) for i, n_ in enumerate(((0, 1), (1, 0), (0, 1), (1, 0))) for t in (.25, .5, .75)]          # the mend
    # the tail, looped up over a second nail, with its bows
    P = curve([(0, bot, z), (.05, bot - .10, .040), (.22, bot - .16, .034), (.40, bot - .02, .030), (.52, bot + .20, .030), (.56, bot + .16, .034), (.57, bot - .05, .032), (.53, bot - .28, .034), (.60, bot - .46, .034)], 5); m.tube(P, .0022, ROPE, CLOTH, 3, **O); nail(m, (.525, bot + .190, .000), 2, 1, .0060, IRONB); m.tube([(.525, bot + .186, -.004), (.525, bot + .190, .044)], .0030, IRONB, METAL, 5, **O)
    n = len(P)
    for k, i in enumerate(range(4, n - 1, 4)):
        p = P[i]; d = norm(P[i + 1] - P[i - 1]); s = np.array((-d[1], d[0], 0)); cc = tint(('#b0432f', '#e8dfc8', '#3f6f86', '#c9a03c', '#5f7f45', '#8a5a7a')[k % 6], r, .85, 1.05); L = r.uniform(.052, .072)
        for e in (-1, 1): a = r.uniform(-.3, .3); w_ = np.array([.004, .018, .021]); mid = [p + (0, 0, .002), p + s * e * L * .55 + d * a * .03 + (0, 0, .010), p + s * e * L + d * a * .05 + (0, -.012, .002)]; strap(m, mid, w_, d + (0, 0, .25 * e), cc, .0014, CLOTH, 1)
    m.tube([(0, top - .02, .0), (0, top - .02, z + .012)], .0036, IRONB, METAL, 5, **O); nail(m, (0, top - .02, z + .012), 2, 1, .0065, IRONB); pr.weather(m, j, .15)


# --------------------------------------------------------- the apothecary ---
def drawers(m, r, W=1.16, D=.34, nx=5, ny=6):
    """The drug run: thirty drawers, a leaf or a root in each. She took what would keep. Two are out altogether, one of those is on the floor with its bottom gone soft, and one was shut on its own label."""
    j = len(m.P); y0, cw, ch = .14, (W - .06) / nx, .142; H = y0 + ny * ch + .012; c = '#5f3a22'; f = D - .012
    for s in (-1, 1): m.box((.026, H, D), c, WOOD, .005, pos=(s * (W / 2 - .013), H / 2, D / 2), fine=True, **O)
    m.box((W + .05, .028, D + .035), c, WOOD, .007, pos=(0, H + .014, (D + .035) / 2), fine=True, **O); m.box((W - .05, y0 - .035, .020), c, WOOD, .004, pos=(0, (y0 - .035) / 2 + .02, f - .02), fine=True, **O)
    m.quad((-W / 2 + .02, y0 - .02, .02), (W / 2 - .02, y0 - .02, .02), (W / 2 - .02, H, .02), (-W / 2 + .02, H, .02), '#17100b', PLAIN, (0, 0, 1), **O)
    for i in range(ny + 1): m.box((W - .05, .014, D - .03), '#6f4629', WOOD, 0, pos=(0, y0 + i * ch, .015 + (D - .03) / 2), **O)
    for i in range(1, nx): m.box((.014, ny * ch, D - .034), '#6f4629', WOOD, 0, pos=(-W / 2 + .03 + i * cw, y0 + ny * ch / 2, .015 + (D - .034) / 2), **O)
    names = dict(zip([(0, 5), (1, 5), (2, 5), (3, 5), (4, 5), (0, 4), (2, 4), (3, 4), (1, 3), (4, 3), (0, 2), (2, 2), (3, 2)], ['MINT', 'SAGE', 'DILL', 'RUE', 'THYME', 'CLOVE', 'SENNA', 'BORAGE', 'FENNEL', 'IRIS', 'ALUM', 'ANISE', 'HOPS']))
    def front(w, h, name, seed):
        g = R_(seed); m.box((w, h, .016), tint('#8a5a34', g, .82, 1.12), WOOD, .004, **O); z = .0082
        with m.at((0, h * .20, z + .0016), roll=g.normal(0, .8)):
            pw = w * .74; ph = .034; m.quad((-pw / 2, -ph / 2, 0), (pw / 2, -ph / 2, 0), (pw / 2, ph / 2, 0), (-pw / 2, ph / 2, 0), tint('#e6dcc0', g, .84, 1.02), CLOTH, (0, 0, 1), **O)
            if name: words(m, name, 0, -.0095, .0190, '#33291f', .0016, .18, 1.0)
            else:                                              # the ink ran
                e_ = pw * g.uniform(.12, .32); stroke(m, [(-pw * .33, .003), (-pw * .05, .004), (e_, .002)], .0105, .0016, '#c3b698', 1)
                for x_ in g.uniform(-pw * .30, e_, 3): stroke(m, [(x_, .001), (x_ + .0008, -g.uniform(.008, .015))], .0036, .0016, '#c3b698', 1)
        m.lathe([(.0055, 0), (.0130, .014), (0, .024)], BRASS, METAL, 6, crease=80, **O); q = pr.local(m, -1); R0, t0 = m.stack[-1]; n_ = m.N[-1] @ R0; m.P[-1] = (np.stack([q[..., 0], -q[..., 2] - h * .20, q[..., 1] + z], -1)) @ R0.T + t0; m.N[-1] = np.stack([n_[..., 0], -n_[..., 2], n_[..., 1]], -1) @ R0.T
    def tray(w, h, L, base=True):                             # the box behind a front, for the ones you can see into
        for s in (-1, 1): m.box((.008, h * .80, L), '#a98353', WOOD, 0, pos=(s * (w / 2 - .010), -h * .06, -L / 2 - .008), **O)
        m.box((w - .03, h * .80, .008), '#a98353', WOOD, 0, pos=(0, -h * .06, -L), **O)
        if base: m.box((w - .02, .006, L), '#8a6a45', WOOD, 0, pos=(0, -h * .44, -L / 2 - .008), **O)
    for i in range(nx):
        for k in range(ny):
            x, y = -W / 2 + .03 + (i + .5) * cw, y0 + (k + .5) * ch; w, h = cw - .020, ch - .020
            if (i, k) in ((1, 4), (3, 1)): continue
            out = {(4, 4): .055, (2, 3): .16, (0, 1): .010}.get((i, k), 0) + r.uniform(0, .004)
            with m.at((x, y, f - .006 + out), yaw=(1.2 if out > .02 else 0)):
                front(w, h, names.get((i, k)), 700 + i * 10 + k)
                if out > .03: tray(w, h, .26); m.quad((-w / 2 + .016, -h * .20, -.012), (w / 2 - .016, -h * .20, -.012), (w / 2 - .016, -h * .16, -.255), (-w / 2 + .016, -h * .16, -.255), '#6f6a48', CLOTH, (0, 1, 0), **O)
    with m.at((-.17, .062, D + .20), yaw=28, pitch=0): front(cw - .02, ch - .02, 'POPPY', 777); tray(cw - .02, ch - .02, .26, False)          # the one on the floor
    m.box((W, H, D), OAK, WOOD, 0, pos=(0, H / 2, D / 2)); pr.drop(m, .03); pr.weather(m, j, .22)


def letters(m, r, W=.42, H=.98):
    """The sight chart. You stood at the counter. Down in the last two rows the damp has done to everyone's eyes what age does."""
    j = len(m.P); z = .017
    for y in (H / 2, -H / 2): m.tube([(-W / 2 - .025, y, z), (-W / 2 - .012, y, z), (0, y, z), (W / 2 + .012, y, z), (W / 2 + .025, y, z)], [.005, .0125, .0115, .0125, .005], '#4a2f1e', WOOD, 8, **O)
    m.grid(lambda u, v: np.stack([(u - .5) * W, (v - .5) * H, z + .0125 + .0024 * np.sin(v * 9 + u * 3) * v * (1 - v) * 4], -1), 6, 14, lambda V: mix(rgb('#ebe2c8') * (.90 + .12 * fbm(V * 7, 2))[..., None], '#a08a5c', np.clip((-.30 - V[..., 1:2] + .10 * noise(V * 6)[..., None]) / .10, 0, .75) + .5 * np.exp(-((V[..., 1:2] + .30 - .05 * noise(V * 5)[..., None]) / .010) ** 2)), CLOTH, **O)
    y = H / 2 - .03; ink = '#241f1c'
    for t, h in (('E', .150), ('TO', .105), ('LHF', .078), ('PDCE', .058), ('OFTLD', .044), ('HCPEFO', .033), ('TLDOEHF', .024), ('CEPHLTO', .017)):
        y -= h + .024; n = len(t); sp = h * .95 + .012; [words(m, ch, (i - (n - 1) / 2) * sp, y, h, ink if h > .02 else '#5a5142', z + .0168, wide=1.35, thick=1.45) for i, ch in enumerate(t)]
    m.box((W * .80, .0040, .0008), '#a8432f', PLAIN, 0, pos=(0, y + .0285, z + .0170), **O); m.tube([(-.15, H / 2, z + .012), (0, H / 2 + .13, .012), (.15, H / 2, z + .012)], .0016, ROPE, LAID, 3, **O); nail(m, (0, H / 2 + .128, .008), 2, 1, .0060, BRASS)
    # the pointer, on its own nail
    x = W / 2 + .085; hook(m, x, H / 2 - .10, .022, .014, .0028); m.tube(loop(.012, 8, 'xy', (x, H / 2 - .108, .022)), .0015, ROPE, CLOTH, 3, **O)
    with m.at((x, H / 2 - .121, .022), roll=1.2): turned(m, [(0, 0), (.0075, -.004), (.0085, -.060), (.0060, -.075), (.0050, -.40), (.0036, -.66), (.0048, -.665), (.0042, -.69), (0, -.692)], '#8a5a36', 7, **O); q = pr.local(m, -1); m.C[-1] = np.where(q[..., 1:2] < -.662, rgb('#ece4d0'), m.C[-1])
    pr.weather(m, j, .10)


def still(m, r):
    """The still. Lavender water, mostly. The pot sits on its own ring of bricks, the neck runs over and down into the tub, and what came out came out a drop at a time into the jar."""
    j = len(m.P); cu = lambda V: mix(mix('#6b3520', '#c47c48', np.clip(2.6 * fbm(V * 7 + 3, 3) - .75, 0, 1)[..., None]), '#6f9080', (.75 * np.clip(5 * (fbm(V * 9 + 11, 3) - .56), 0, 1))[..., None]); px, z = -.33, .30
    for i in range(7):                                       # its hearth
        a = i * TAU / 8 + 1.96
        with m.at((px + .185 * C(a), 0, z + .185 * Sn(a)), yaw=-math.degrees(a) + 90): m.box((.142, .070, .085), tint('#a5583d', r, .8, 1.1), STONE, .008, pos=(0, .035, 0), fine=False, **O); m.box((.140, .068, .083), tint('#a5583d', r, .8, 1.1), STONE, .008, pos=(.012, .1055, 0), **O)
    y = .140; m.lathe([(0, y - .02), (.13, y - .015), (.195, y + .02), (.225, y + .10), (.205, y + .19), (.130, y + .245), (.098, y + .262), (.098, y + .300), (.106, y + .304), (.106, y + .318), (.098, y + .322)], '#c07a48', METAL, 18, arc=359.99, crease=50, **O); m.C[-1] = cu(pr.local(m, -1)); m.P[-1] += m.stack[-1][0] @ np.array((px, 0, z))
    t = y + .322; m.lathe([(.098, t), (.104, t + .004), (.104, t + .020), (.092, t + .026), (.118, t + .070), (.130, t + .120), (.112, t + .172), (.070, t + .205), (.040, t + .225)], '#c07a48', METAL, 18, arc=359.99, crease=50, **O); m.C[-1] = cu(pr.local(m, -1)); m.P[-1] += m.stack[-1][0] @ np.array((px, 0, z))
    top = t + .215; tx = .34; m.tube(curve([(px, top, z), (px + .015, top + .070, z), (px + .10, top + .115, z), (px + .24, top + .065, z), (tx - .20, top - .10, z), (tx - .10, top - .235, z), (tx - .085, top - .33, z)], 3), [.040, .040, .039, .038, .036, .034, .032, .030, .028, .026, .024, .023, .022, .021, .020, .019, .018, .018, .018], '#c07a48', METAL, 8, **O); m.C[-1] = cu(pr.local(m, -1))
    for s in (-1, 1): m.tube([(px + s * .200, y + .185, z), (px + s * .262, y + .205, z), (px + s * .268, y + .150, z), (px + s * .222, y + .115, z)], [.008, .0095, .0095, .008], '#9a5a34', METAL, 6, **O)
    # the tub it cools in, on a stool, still with its coil
    n = 14; R0, R1, h0, h1 = .185, .215, .25, .66
    for i in range(n):
        a0, a1 = i * TAU / n + .012, (i + 1) * TAU / n - .012; q = lambda R, a, y_: (tx + R * C(a), y_, z + R * Sn(a)); e = r.uniform(-.004, .004); cc = tint('#8a5f38', r, .8, 1.1); mid = (a0 + a1) / 2; o_ = np.array((C(mid), 0, Sn(mid)))
        m.quad(q(R0, a1, h0), q(R0, a0, h0), q(R1, a0, h1 + e), q(R1, a1, h1 + e), cc, WOOD, tuple(o_), **O); m.quad(q(R0 - .016, a0, h0), q(R0 - .016, a1, h0), q(R1 - .016, a1, h1 + e), q(R1 - .016, a0, h1 + e), cc * .7, WOOD, tuple(-o_), **O); m.quad(q(R1, a1, h1 + e), q(R1, a0, h1 + e), q(R1 - .016, a0, h1 + e), q(R1 - .016, a1, h1 + e), cc, WOOD, (0, 1, 0), **O)
    with m.at((tx, 0, z)):
        for y_ in (.30, .585): R = R0 + (R1 - R0) * (y_ - h0) / (h1 - h0); m.lathe([(R - .002, y_ - .016), (R + .0045, y_ - .015), (R + .0065, y_ + .015), (R + .0005, y_ + .016)], IRONB, METAL, 14, arc=359.99, **O)
        m.lathe([(R1 - .022, .560), (0, .556)], '#4f5a4c', PLAIN, 14, arc=359.99, flip=False, **O)          # rain, or what the lake left
        q = np.linspace(0, 1, 15); a = math.pi + q * TAU * 1.0; m.tube(np.stack([.112 * np.cos(a), .600 - .052 * q, .112 * np.sin(a)], 1), .0145, '#b06c3e', METAL, 6, **O)
        m.box((.34, .030, .34), '#7a5232', WOOD, .006, pos=(0, .235, 0), fine=True, **O)
        for sx in (-1, 1):
            for sz in (-1, 1): beam(m, (sx * .150, 0, sz * .150), (sx * .125, .222, sz * .125), .034, .034, '#6f4a2c', r)
        m.tube([(.05, .345, .165), (.07, .335, .235), (.075, .312, .262), (.075, .285, .266)], [.013, .012, .012, .012], '#b06c3e', METAL, 8, **O)
    with m.at((tx + .075, 0, z + .266)): m.lathe([(0, 0), (.044, 0), (.048, .008), (.048, .095), (.026, .125), (.024, .150), (.030, .156), (.030, .162), (.022, .162)], '#9fb5a4', GLASS, 12, arc=359.99, **O)
    m.box((1.16, .95, .52), OAK, WOOD, 0, pos=(0, .475, z)); pr.drop(m, .05); pr.weather(m, j, .25)


def measures(m, r, W=.98):
    """Pewter measures, a gill up to a quart, each on its hook by the handle; a copper funnel; and the row of dents where they swung."""
    j = len(m.P); plank(m, (W, .080, .022), '#6d4a2c', (0, 0, .011), r, .005, .2, nails=((-.95, 0), (.95, 0)), **O); z = .062
    for i, (x, h) in enumerate(((-.375, .175), (-.175, .145), (.0, .118), (.150, .094), (.272, .072), (.390, 0))):
        m.tube([(x, .0, .020), (x, -.002, .050), (x, .004, z + .002), (x, .018, z + .006)], [.0042, .0040, .0036, .0028], BRASS, METAL, 5, **O)
        if i == 4: continue                                  # the smallest walked, long before the water
        if h:
            R = h * .36; c = ('#8f9292', '#84898b', '#9a9b96', '#8a8c8c')[i]
            # hangs from the top of its handle, mouth to one side and a little up
            with m.at((x, -.004, z), roll=(4, -6, 3, -4)[i]):
                k = R * 1.62; m.tube(curve([(-R * .10, -h * .20 - .008, 0), (-R * .06, -.004, 0), (R * .30, -.0045, 0), (R * .55, -h * .16, 0), (R * .55, -h * .16, 0)][:3] + [(R * 1.05, -h * .10, 0), (h * .74, -h * .26, 0)], 2), h * .030 + .0014, c, METAL, 6, **O)
                with m.at((-h * .16, -h * .16 - R * .98, 0), roll=-90):
                    m.lathe([(0, 0), (R * 1.05, 0), (R * 1.05, h * .05), (R * .98, h * .09), (R * .86, h * .55), (R * .80, h * .84), (R * .89, h), (R * .84, h)], c, METAL, 12, arc=359.99, **O); m.lathe([(R * .84, h), (R * .76, h * .84), (0, h * .30)], '#5d6061', METAL, 12, arc=359.99, flip=False, **O)
        else:
            m.tube([(x - .066, -.060, z - .004), (x - .050, -.026, z), (x, -.0005, z + .002), (x + .050, -.026, z), (x + .066, -.060, z - .004)], .0020, '#8a4a2a', METAL, 4, **O)
            with m.at((x, -.058, z - .004), roll=180): m.lathe([(.066, .0), (.069, .004), (.066, .008), (.054, .040), (.016, .095), (.0125, .105), (.0075, .165)], '#b06c3e', METAL, 14, arc=359.99, **O)
    pr.weather(m, j, .2)


def scripts(m, r):
    """Prescriptions, spiked as they were made up. Three wires, three years. The top ones are still legible, if you could ever read them."""
    j = len(m.P); m.box((.46, .062, .018), '#6d4a2c', WOOD, .005, pos=(0, 0, .009), fine=True, **O); [nail(m, (s * .20, 0, .018), 2, 1, .0055, BRASS) for s in (-1, 1)]
    for i, (x, n) in enumerate(((-.130, 9), (.015, 13), (.150, 4))):
        m.tube([(x, .008, .012), (x, .008, .050), (x, .005, .085), (x, -.004, .099), (x, -.006, .110), (x, .002, .120), (x, .016, .124), (x, .040, .123)], .0018, IRONL, METAL, 5, **O); e = 0.
        for k in range(n):
            w, h = r.uniform(.080, .100), r.uniform(.115, .160); zz = .024 + k * .0048 + .001 * r.random(); a = r.normal(0, 5) + (12 if k == n - 1 and i == 1 else 0); c = tint(('#e6dcc0', '#d9cba4', '#cfd4cc', '#e0cfb4')[int(r.integers(4))], r, .82, 1.02); cu = r.uniform(.004, .022) if k == n - 1 else r.uniform(0, .006); y1 = .008 - .0024 * k * (k > 8)
            with m.at((x, .006, zz), roll=a):
                f = lambda u, v: np.stack([(u - .5) * w, .014 - (1 - v) * h, cu * (1 - v) ** 2 + 0 * u], -1); m.grid(f, 1, 3 if k == n - 1 else 1, c, CLOTH, k > n - 3, **O)
                if k == n - 1: [stroke(m, [(-w * .36, -.028 - q * .0155), (-w * .10, -.026 - q * .0155), (w * .08, -.030 - q * .0155), (w * (.34 - .16 * r.random()), -.027 - q * .0155)], .0026, float(cu * ((.042 + q * .0155) / h) ** 2) + .0024, ('#3b3f63', '#4a3a34')[i % 2], 2) for q in range(6 if h > .13 else 4)]; disc(m, 0, 0, .0030, .0020, '#4a4036', 5)
    pr.weather(m, j, .15)


def crocodile(m, r, L=1.55, up=.34):
    """Every apothecary had one, to show he had been somewhere or knew a man who had. Its stuffing is straw. It hangs from two cords, tail to the wall, and it has seen the water come up to it and go down again."""
    j = len(m.P); g = rgb('#6f6a42'); belly = rgb('#c2b083'); n = 14; a = np.linspace(0, TAU, n + 1); y0 = -up - .085
    #        x      half width  height up  down   centre
    S = np.array([[.775, .012, .010, .006, .012], [.770, .034, .018, .012, .010], [.735, .040, .021, .014, .006], [.66, .036, .020, .014, .002], [.56, .046, .025, .018, .000], [.495, .066, .043, .024, .000], [.44, .078, .050, .030, .000], [.38, .074, .046, .038, .000], [.31, .066, .046, .044, .000], [.23, .086, .060, .060, -.002], [.10, .112, .072, .080, -.006], [-.06, .116, .074, .086, -.008], [-.20, .098, .066, .074, -.004], [-.30, .070, .054, .054, .000], [-.42, .050, .044, .040, .004], [-.56, .034, .034, .028, .010], [-.68, .020, .024, .018, .018], [-.775, .006, .010, .006, .026]])
    bend = lambda x: .10 * np.sin((x + .2) * 2.2) * (x < -.2) * np.abs(x + .2) * 3.0
    def ring(s): x, w, u, d, c = s; q = np.sin(a); k = np.where(q > 0, u, d); return np.stack([x + 0 * a, y0 + c + k * np.sign(q) * np.abs(q) ** .85, bend(x) + w * np.sign(np.cos(a)) * np.abs(np.cos(a)) ** .80], 1)
    V = np.array([ring(s) for s in S]); skin(m, V, '#ffffff', CLOTH, 70); q = pr.local(m, -1); hgt = (q[..., 1] - y0); side = np.clip((hgt + .012) / .030, 0, 1)[..., None]; ch_ = .84 + .34 * (np.sin(q[..., 0] * 105) * np.sin(q[..., 2] * 90) > .1)[..., None] * side; m.C[-1] = mix(belly * (.86 + .16 * np.sin(q[..., 0:1] * 160)), g, side) * ch_
    if m.P[-1].shape and np.sum((m.N[-1] @ m.stack[-1][0])[..., 1] * hgt) < 0: m.P[-1] = m.P[-1][:, ::-1]; m.N[-1] = -m.N[-1][:, ::-1]; m.C[-1] = m.C[-1][:, ::-1]
    # the mouth: a dark seam with teeth standing over it
    for s in (-1, 1):
        X = np.linspace(.752, .455, 12); W = np.interp(-X, -S[:, 0], S[:, 1]); P = np.stack([X, y0 + .0010 + .006 * np.sin((.75 - X) * 24) + .010 * np.clip((.52 - X) / .06, 0, 1), s * (W * 1.012 + .0008)], 1); m.tube(P, .0030, '#2a1d14', CLOTH, 3, **O)
        T = []
        for i in range(11): x = .748 - i * .0255; w = float(np.interp(-x, -S[:, 0], S[:, 1])) * 1.03 + .0015; y = y0 + .004 + .006 * math.sin((.75 - x) * 24); h = (.0135 if i % 3 else .020); up_ = -1 if i % 2 else 1; T += [[(x - .0045, y, s * w), (x + .0045, y, s * w), (x, y - h * up_, s * (w + .002))]]
        T = np.array(T); N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); T[N[:, 2] * s < 0] = T[N[:, 2] * s < 0][:, ::-1]; m.tris(T, np.tile((0., 0., float(s)), (len(T), 3, 1)), '#efe6c8', PLAIN, **O)
        # eye: a boss with a glass bead
        m.ball(.0230, tint('#6f6a42', r, .8, .9), CLOTH, (.455, y0 + .046, s * .046), .85, 8, 5, **O); m.ball(.0115, '#d8a03a', PLAIN, (.462, y0 + .051, s * .0605), 1, 7, 5, **O); m.ball(.0046, '#17100b', PLAIN, (.465, y0 + .052, s * .0705), 1.5, 5, 3, **O); m.ball(.0085, '#4a452c', CLOTH, (.758, y0 + .026, s * .013), .7, 6, 3, **O)
        # legs, stiff, with the wires inside them
        for x, w, fw in ((.20, .088, 1), (-.215, .092, -1)):
            P = [(x, y0 - .020, s * w * .70), (x + .005, y0 - .040, s * (w + .055)), (x + .035 * fw, y0 - .062, s * (w + .095)), (x + .060, y0 - .118, s * (w + .100)), (x + .085, y0 - .130, s * (w + .105))]; m.tube(P, [.036, .031, .022, .017, .014], tint('#6f6a42', r, .85, 1.0), CLOTH, 7, **O)
            for k in range(4): b = math.radians(-34 + k * 23) ; o = np.array(P[-1]); d = np.array((C(b), -.28, Sn(b))); m.tube([o - d * .010, o + d * .030, o + d * .052], [.0085, .0065, .0012], '#6a6340', CLOTH, 3, **O)
    # scutes: two rows down the back that run together on the tail
    T, N = [], []
    for i in range(30):
        x = .29 - i * .0345; row = S[::-1]; u, w, c = (float(np.interp(x, row[:, 0], row[:, k])) for k in (2, 1, 4)); one = x < -.42
        for s in ((0,) if one else (-1, 1)):
            z_ = bend(x) + s * w * .34; yy = y0 + c + u * (.985 if one else .93); h = .026 if x < -.25 else .015; b = .0155; t_ = .0050; p = np.array([[x + b, yy - .004, z_], [x - b, yy - .004, z_], [x - b * .8, yy + h, z_]])
            for e in (-1, 1): a_, b_, c_ = p + (0, 0, 0), p + (0, 0, 0), p; q_ = np.array([p[0] + (0, 0, 0), p[1] + (0, 0, e * t_), p[2]]); q0 = np.array([p[0], p[1] + (0, 0, e * t_), p[2]]); nn = np.cross(q0[1] - q0[0], q0[2] - q0[0]); q0 = q0 if nn[2] * e > 0 else q0[::-1]; T.append(q0); N.append([norm(nn * np.sign(nn[2] * e))] * 3)
    m.tris(np.array(T), np.array(N), tint('#57522f', r), CLOTH, **O)
    # the seam down its belly has let go at one place
    for k in range(7): x = .12 - k * .045; row = S[::-1]; d, c = (float(np.interp(x, row[:, 0], row[:, q])) for q in (3, 4)); m.tube([(x - .008, y0 + c - d - .0012, -.013), (x, y0 + c - d - .0030, 0), (x + .008, y0 + c - d - .0012, .013)], .0016, '#4a3524', CLOTH, 3, **O)
    for k in range(6): b = r.uniform(-1, 1, 3); o = np.array((-.17, y0 - .072, .012)); m.tube([o, o + (b[0] * .02, -.030, b[2] * .02), o + (b[0] * .055, -.055 - .03 * r.random(), b[2] * .05)], .0013, tint('#d9bd6a', r, .8, 1.1), CLOTH, 3, **O)
    # the slings it hangs in: each a cord right round it, up to a hook in the joist
    for x in (.16, -.27):
        row = S[::-1]; w, u, d, c = (float(np.interp(x, row[:, 0], row[:, k])) for k in (1, 2, 3, 4)); q = np.radians(np.linspace(90, 450, 15)); lo = np.stack([0 * q + x, y0 + c + np.where(np.sin(q) > 0, u, d) * 1.05 * np.sign(np.sin(q)) * np.abs(np.sin(q)) ** .85, bend(x) + (w * 1.05) * np.sign(np.cos(q)) * np.abs(np.cos(q)) ** .8], 1); m.tube(lo, .0042, ROPE, LAID, 4, **O); e = lo[0]; m.tube([e, (x, -.030, bend(x))], .0042, ROPE, LAID, 5, **O); m.ball(.0095, ROPE, CLOTH, tuple(e + (0, .006, 0)), 1, 6, 4, **O); m.tube([(x, .02, bend(x)), (x, -.018, bend(x)), (x + .008, -.030, bend(x)), (x, -.040, bend(x)), (x - .008, -.030, bend(x))], .0036, IRONB, METAL, 5, **O)
    pr.weather(m, j, .18)


# ------------------------------------------------------------- where it goes ---
# room -> (what, seed, where, along the wall, height). back and front run along x, left and right along z; 'floor' and 'joist' give (x, z, yaw). A last number: how far it stands off, for the skirting board and the rail along the dado.
PLACES = dict(
    mill=((bills, 1, 'back', 1.80, 1.62), (truck, 2, 'back', .62, 0), (ark, 3, 'back', -1.05, 0, .045), (sieves, 4, 'right', -2.02, 1.78), (tallyboard, 5, 'front', 1.30, 1.52),
          (burr, 6, 'left', .42, 0, .030), (bail, 7, 'left', .02, 2.10), (steelyard, 8, 'joist', (2.70, -2.62, 0), 0)),
    bakery=((trough, 11, 'left', 1.55, 0), (rail, 12, 'back', .20, 1.52), (sheaf, 13, 'back', .20, 2.22), (tallysticks, 14, 'left', .02, 1.66), (irons, 15, 'right', -1.25, 1.90), (pricelist, 16, 'left', 1.55, 2.38)),
    school=((abacus, 21, 'back', -3.40, 0), (geometry, 22, 'back', -2.72, 1.86), (alphabet, 23, 'back', -.60, 2.53), (clock, 24, 'back', 1.72, 2.43), (nature, 25, 'left', -2.66, 1.36), (monitors, 26, 'front', -1.12, 1.55), (shoal, 27, 'joist', (1.10, -1.70, 0), 0)),
    blue=((pans, 31, 'left', -.30, 1.78), (sampler, 32, 'right', -1.75, 1.62), (horse, 33, 'floor', (3.48, -2.50, 233), 0), (rods, 34, 'left', 1.20, 2.64), (calendar, 35, 'back', .06, 1.78), (cage, 36, 'joist', (-3.70, -2.50, 20), 0), (kite, 37, 'front', -.10, 3.36)),
    apothecary=((drawers, 41, 'back', 2.98, 0, .045), (letters, 42, 'left', 1.08, 1.70), (still, 43, 'right', -2.12, 0, .030), (measures, 44, 'right', -2.10, 1.56), (scripts, 45, 'front', 1.36, 1.52), (crocodile, 46, 'joist', (-1.60, -1.90, -90), 0)))

def dress(m, kind, w, d, n, sh, wins=None):
    """Call it last in a house's rooms(): it draws from no one's dice but its own and needs nothing back."""
    iw, idp = w / 2 - .4, d / 2 - .4; off = .046          # the plaster's face, from there
    for f, seed, where, u, y, *far in PLACES.get(kind, ()):
        off = .046 - sum(far); at = dict(back=lambda: ((u, y, -idp - off), 0), front=lambda: ((u, y, idp + off), 180), left=lambda: ((-iw - off, y, u), 90), right=lambda: ((iw + off, y, u), -90), floor=lambda: ((u[0], y, u[1]), u[2]), joist=lambda: ((u[0], sh - .165, u[1]), u[2]))[where]()
        p, yaw = at; p = (p[0], p[1] + (.031 if where != 'joist' and y == 0 else 0), p[2])
        with m.at(p, yaw=yaw): f(m, R_(9000 + seed))


SHOW_ = dict(drawers=(0, (0, .55), 1.5), letters=(1.55, (0, 1.55), 1.15), still=(0, (0, .5), 1.5), measures=(1.55, (0, 1.45), 1.1), scripts=(1.5, (0, 1.42), .65), crocodile=(2.0, (0, 1.6), 1.35), pans=(1.65, (0, 1.48), 1.3), sampler=(1.6, (0, 1.6), .8), horse=(0, (0, .42), 1.15), rods=(1.7, (0, 1.5), 1.9), calendar=(1.6, (0, 1.40), .75), cage=(2.2, (0, 1.58), .8), kite=(1.7, (.1, 1.35), 1.6), abacus=(0, (0, .75), 1.75), alphabet=(1.5, (-.9, 1.5), 1.5), clock=(1.5, (0, 1.42), .85), monitors=(1.5, (0, 1.5), .95), shoal=(2.0, (0, 1.72), 1.1), nature=(1.3, (0, 1.33), 1.0), geometry=(1.6, (0, 1.42), 1.2), trough=(0, (0, .70), 1.9), rail=(1.6, (0, 1.45), 1.35), tallysticks=(1.6, (0, 1.48), 1.0), sheaf=(1.5, (0, 1.5), 1.05), irons=(1.6, (0, 1.48), 1.9), pricelist=(1.5, (0, 1.52), 1.7))
