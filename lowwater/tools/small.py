"""Small things you can pick up for no reason. Each is f(m), its origin in its middle, so it turns in the hand as it would; the game stands it on its lowest point."""
import math
import numpy as np
from kit import *
import props as pr

TAU, GLASSY = 2 * math.pi, METAL
dice = np.random.default_rng

def label(m, r, y, w, h, c='#e6d9b8', lines=3, ink='#4a3626'):
    """Paper pasted round a bottle, with what was printed on it."""
    f = lambda k: lambda u, v: np.stack([(r + k) * np.sin((u - .5) * w / r), y + (v - .5) * h, (r + k) * np.cos((u - .5) * w / r)], -1)
    m.grid(f(.0004), 12, 4, lambda V: rgb(c) * (.80 + .32 * fbm(V * 60 + 2, 2))[..., None], PLAIN, solid=False)
    for s in (-1, 1): m.tube(f(.0007)(np.linspace(.05, .95, 13), np.full(13, .5 + s * .42)), .0006, ink, PLAIN, 4, solid=False)
    for i in range(lines):
        k = .46 - .10 * i; m.tube(f(.0007)(np.linspace(.5 - k * .8, .5 + k * .8, 9), np.full(9, .70 - .20 * i)), .0016 if i == 0 else .0008, ink, PLAIN, 4, solid=False)

def bottle(m):                   # a wine bottle, corked again and never drunk
    with m.at((0, -.140, 0)):
        c = '#2f5a3c'; m.lathe([(0, .012), (.020, .006), (.030, 0), (.0345, .003), (.0365, .010), (.0365, .150), (.0350, .164), (.0290, .180), (.0195, .196), (.0148, .212), (.0138, .250)], c, GLASSY, 30, solid=False)
        m.lathe([(.0138, .250), (.0168, .251), (.0172, .256), (.0168, .262), (.0145, .264), (.0112, .2645)], c, GLASSY, 26, solid=False)
        m.lathe([(.0106, .258), (.0110, .272), (.0104, .2765), (0, .2772)], '#b98f5e', PLAIN, 18, solid=False); label(m, .0365, .088, .074, .062)

def flask(m):                    # the chemist's: brown, square shoulders, a stopper of ground glass
    with m.at((0, -.084, 0)):
        c = '#6f4320'; m.lathe([(0, .004), (.026, .002), (.030, 0), (.0335, .004), (.0340, .010), (.0340, .098), (.0325, .106), (.0260, .114), (.0165, .119), (.0140, .124), (.0140, .134)], c, GLASSY, 30, solid=False)
        m.lathe([(.0140, .134), (.0195, .135), (.0200, .139), (.0190, .142), (.0125, .1425)], c, GLASSY, 26, solid=False)
        m.lathe([(.0110, .140), (.0100, .146), (.0085, .150), (.0125, .154), (.0145, .160), (.0130, .166), (.0070, .1695), (0, .170)], '#8a5a30', GLASSY, 20, solid=False); label(m, .0340, .060, .060, .052, '#efe6cf', 3, '#7a2f26')

def balsam(m):                   # Elder Balsam, off the apothecary's counter
    with m.at((0, -.1, 0)): pr.balsam(m, dice(7), 1.25)
def cup(m):
    with m.at((-.012, -.041, 0)): pr.mug(m, dice(4), '#4d7d92')
def cup2(m):
    with m.at((-.012, -.041, 0)): pr.mug(m, dice(9), '#c4553a')
def dish(m):
    with m.at((0, -.012, 0)): pr.plate(m, dice(3), .105)
def can1(m):
    with m.at((0, -.085, 0)): pr.tin(m, dice(5))
def can2(m):
    with m.at((0, -.06, 0)): pr.tin(m, dice(12))

def loaftin(m):                  # folded out of one sheet, its corners tucked over the ends and a wire rolled into the rim; black inside with sixty years of bread
    L, W, H, t = .130, .058, .080, .90
    def side(a, b, s):                                       # one wall from corner a to b; s: outside or in
        def f(u, v): k = (t + (1 - t) * v); x = (a[0] + (b[0] - a[0]) * u) * k; z = (a[1] + (b[1] - a[1]) * u) * k; n = np.array([a[0] + b[0], a[1] + b[1]]); n = n / np.linalg.norm(n); q = .0016 * np.sin(u * math.pi) * np.sin(v * math.pi) - (.0011 if s < 0 else 0); return np.stack([x + n[0] * q, -H / 2 + H * v, z + n[1] * q], -1)
        worn = lambda V: rgb('#5c5d5c' if s > 0 else '#35322f') * (.62 + .75 * fbm(V * 42 + 5 * s, 3))[..., None] * (1 - .30 * np.clip((-V[..., 1] - .012) / .03, 0, 1))[..., None]
        j = len(m.P); m.grid(f, 14, 8, worn, METAL, solid=False); q = m.P[j]; n = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); mid = np.array([a[0] + b[0], 0, a[1] + b[1]]) * s
        if (n @ mid).mean() < 0: m.P[j] = q[:, ::-1]; m.N[j] = m.N[j][:, ::-1]; [getattr(m, l).__setitem__(j, getattr(m, l)[j][:, ::-1]) for l in 'CSG' if np.ndim(getattr(m, l)[j]) > 1]
        m.N[j] = m.N[j] * np.sign((m.N[j].reshape(-1, 3) @ mid).mean())
    O = [(-L, -W), (L, -W), (L, W), (-L, W)]
    for i in range(4): [side(O[i], O[(i + 1) % 4], s) for s in (1, -1)]
    for y, n, c in ((-H / 2, -1, '#454442'), (-H / 2 + .0011, 1, '#2b2826')): m.grid(lambda u, v: np.stack([(u - .5) * 2 * L * t, u * 0 + y, (v - .5) * 2 * W * t], -1), 10, 5, lambda V: rgb(c) * (.6 + .8 * fbm(V * 40, 3))[..., None], METAL, solid=False); m.N[-1] = np.abs(m.N[-1]) * (0, n, 0)
    R = np.concatenate([[(x * L - x * .008 * (1 - math.cos(q)) if 0 else (x * (L - .006) + .006 * math.cos(q)), H / 2, z * (W - .006) + .006 * math.sin(q)) for q in np.radians(np.linspace(a, a + 90, 5))] for x, z, a in ((1, 1, 0), (-1, 1, 90), (-1, -1, 180), (1, -1, 270))]); m.tube(np.concatenate([R, R[:2]]), .0030, '#767a7c', METAL, 8, solid=False)
    for x in (-1, 1):                                        # the folded ears, one lapped over the other and riveted
        for z in (-1, 1):
            q = lambda e, y: (x * ((t + (1 - t) * (y / H + .5)) * L + .0012), y, z * W * (t + (1 - t) * (y / H + .5)) * e); A, B, C = q(1, H / 2 - .003), q(.12, H / 2 - .003), q(1, -H / 2 + .004); m.tris([[A, B, C]], [[(x, 0, 0)] * 3], '#666866', METAL, solid=False)
        m.ball(.0042, '#83878a', METAL, (x * (L * .985 + .0015), H * .26, 0), .5, 10, 5, solid=False)

def spoon(m):                    # beech, boiled pale, one side of it worn flat on the bottom of a pan
    c = lambda V: rgb('#c79a63') * (.74 + .42 * fbm(V * (120, 120, 14) + 2, 3))[..., None] * (1 - .28 * np.clip((-V[..., 2] - .06) / .05, 0, 1))[..., None]
    P = np.array([(0, .003 * math.sin(z * 14), z) for z in np.linspace(-.062, .140, 15)]); r = np.interp(P[:, 2], [-.062, -.03, .08, .125, .140], [.0062, .0052, .0062, .0078, .0050])
    m.tube(P, r, '#c79a63', DEAD, 12, solid=False)
    def bowl(s):
        def f(u, v): a, k = u * TAU, np.sin(v * math.pi / 2); x, z = np.cos(a) * .029 * k, np.sin(a) * .042 * k; d = .0145 * (1 - k ** 2) ** .8 if s < 0 else .0100 * (1 - k ** 2); return np.stack([x * (1 if s < 0 else .95) + .002 * (np.sin(a) < -.6) * k, .004 - d, -.095 + z * (1 if s < 0 else .95)], -1)
        return f
    m.grid(bowl(-1), 26, 8, c, DEAD, solid=False); m.N[-1] = m.N[-1] * np.sign(-m.N[-1][..., 1:2].mean()); m.grid(bowl(1), 26, 8, lambda V: c(V) * .82, DEAD, solid=False); m.N[-1] = m.N[-1] * np.sign(m.N[-1][..., 1:2].mean())
    q = np.linspace(0, TAU, 27); m.tube(np.stack([np.cos(q) * .0283, q * 0 + .0042, -.095 + np.sin(q) * .0412], 1), .0016, '#c79a63', DEAD, 6, solid=False)

def novel(m, cover='#7a3a34', seed=2):   # it has been in and out of a satchel: corners gone soft, and swollen at the open side
    H, D, T = .178, .118, .026; r = dice(seed); edge = lambda y, z: 1 + .16 * np.clip(-z / D + .1, 0, 1)
    for s in (-1, 1):
        def board(u, v, s=s, o=0.0): y, z = (u - .5) * H, (v - .5) * D; k = np.minimum(H / 2 - np.abs(y), D / 2 - np.abs(z)); return np.stack([s * (T / 2 * edge(y, z) + o + .0010 * np.sin(y * 30 + 1)), y, z], -1)
        cloth = lambda V: rgb(cover) * (.80 + .36 * fbm(V * 55, 3) + .26 * np.clip(1 - np.minimum(H / 2 - np.abs(V[..., 1]), D / 2 - np.abs(V[..., 2])) / .006, 0, 1))[..., None]
        for o, n in ((0.0, s), (-.0024, -s)): m.grid(lambda u, v: board(u, v, s, o), 14, 10, cloth, CLOTH, solid=False); m.N[-1] = m.N[-1] * np.sign(m.N[-1][..., :1].mean() * n)
        E = [(u, 0.) for u in np.linspace(0, 1, 9)] + [(1., v) for v in np.linspace(0, 1, 7)[1:]] + [(u, 1.) for u in np.linspace(1, 0, 9)[1:]] + [(0., v) for v in np.linspace(1, 0, 7)[1:]]; E = np.array(E); m.tube(board(E[:, 0], E[:, 1], s, -.0012), .0015, np.asarray(rgb(cover)) * 1.15, CLOTH, 6, solid=False)
    def spine(u, v): a = (u - .5) * math.pi; return np.stack([np.sin(a) * (T / 2 + .0006), (v - .5) * H, D / 2 - .001 + np.cos(a) * .0075], -1)
    m.grid(spine, 12, 10, lambda V: rgb(cover) * (.74 + .40 * fbm(V * 55, 3))[..., None], CLOTH, solid=False)
    for y in (-.060, .045, .062): m.tube(spine(np.linspace(.08, .92, 13), np.full(13, .5 + y / H)) + (0, 0, .0004), .0011, '#c79a4a', METAL, 5, solid=False)
    for a, b, n in (((0, 1, 0), (0, 0, 1), 1), ((0, -1, 0), (0, 0, 1), 1)): m.grid(lambda u, v: np.stack([(u - .5) * (T - .004) * edge(0, (v - .5) * D), u * 0 + a[1] * (H / 2 - .0045), (v - .5) * (D - .008)], -1), 12, 6, lambda V: rgb('#d9caa4') * (.80 + .24 * np.sin(V[..., 0] * 5200) * .5 + .12 * fbm(V * 40, 2))[..., None], PLAIN, solid=False); m.N[-1] = np.abs(m.N[-1]) * a
    m.grid(lambda u, v: np.stack([(u - .5) * (T - .004) * 1.13, (v - .5) * (H - .009), u * 0 - D / 2 + .004 + .0022 * np.sin(u * math.pi)], -1), 24, 6, lambda V: rgb('#d9caa4') * (.74 + .22 * (np.sin(V[..., 0] * 3100 + 3 * noise(V * 20)) > 0) + .12 * fbm(V * 30, 2))[..., None], PLAIN, solid=False); m.N[-1] = np.abs(m.N[-1]) * (1, 1, -1)
def novel2(m): novel(m, '#3c5a4e', 7)

def redball(m):                  # india rubber, a cream band round it, and scuffed all over
    R = .066; hide = lambda V: (np.where((np.abs(V[..., 1]) < .0135)[..., None], rgb('#e2d3ac'), rgb('#b23b2c')) * (.74 + .44 * fbm(V * 34 + 4, 3))[..., None])
    m.grid(lambda u, v: np.stack([R * np.sin(v * math.pi) * np.cos(u * TAU), -R * np.cos(v * math.pi), R * np.sin(v * math.pi) * np.sin(u * TAU)], -1), 40, 58, hide, PLAIN, solid=False); pr.point_out(m, (0, 0, 0))
    for y in (-.0135, .0135): q = np.linspace(0, TAU, 41); r = math.sqrt(R * R - y * y) + .0002; m.tube(np.stack([r * np.cos(q), q * 0 + y, r * np.sin(q)], 1), .0011, '#6b2119', PLAIN, 5, solid=False)
    m.lathe([(0, R + .0006), (.004, R + .0004), (.0052, R - .0012)], '#3a1712', PLAIN, 12, solid=False)

def yacht(m):                    # carved from one piece by somebody's father; it floats
    X = lambda u: -(u - .47) * .30; b = lambda u: .044 * np.minimum(1, np.maximum(1 - np.maximum(u - .30, 0) ** 2.3 / .44, 0) ** .75) * np.interp(u, [0, .15, .3], [.70, .92, 1]); top = lambda u: .010 + .015 * (u - .35) ** 2 * 2.4; keel = lambda u: -.040 + .046 * np.clip((u - .55) / .45, 0, 1) ** 2.2 + .012 * np.clip((.12 - u) / .12, 0, 1)
    def side(u, v): a = (v - .5) * math.pi; w = b(u) * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .8; return np.stack([w, keel(u) + (top(u) - keel(u)) * (1 - np.cos(a) ** 1.15), X(u)], -1)
    paint = lambda V: np.where((V[..., 1] > -.012)[..., None], rgb('#e8dfc6'), rgb('#a63a2c')) * (.76 + .42 * fbm(V * 40, 3))[..., None]
    m.grid(side, 28, 20, paint, PLAIN, solid=False); pr.point_out(m, (0, 0, 0)); q = np.linspace(0, 1, 25)
    m.grid(lambda u, v: np.stack([(v - .5) * 2 * b(u) * .97, top(u) - .003, X(u)], -1), 24, 8, lambda V: rgb('#b98d58') * (.80 + .30 * fbm(V * (160, 10, 12), 2) - .30 * (np.abs(np.sin(V[..., 0] * 330)) > .985))[..., None], DEAD, solid=False); m.N[-1] = m.N[-1] * np.sign(m.N[-1][..., 1:2].mean())
    z = b(np.zeros(9)) * np.linspace(-1, 1, 9); T = side(np.zeros(9), np.linspace(0, 1, 9)); c0 = np.array([0, float(top(0.)) - .002, X(0.)]); m.tris([[c0, T[i], T[i + 1]] for i in range(8)], [[(0, 0, 1)] * 3] * 8, '#d8ceb2', PLAIN, solid=False)
    for s in (-1, 1): m.tube([(s * float(b(u)) * .985, float(top(u)) + .0004, X(u)) for u in q[:-1]] + [(0, float(top(1.)), X(1.))], .0022, '#8a5a34', DEAD, 6, solid=False)
    m.box((.030, .012, .046), '#2f6a8f', PLAIN, .003, pos=(0, .013, .040), fine=True, solid=False); m.box((.034, .003, .052), '#e8dfc6', PLAIN, .001, pos=(0, .0205, .040), fine=True, solid=False)
    m.tube([(0, .006, -.012), (0, .190, -.010)], [.0032, .0018], '#a9824f', DEAD, 9, solid=False); m.tube([(0, .040, -.008), (.004, .034, .100)], [.0022, .0016], '#a9824f', DEAD, 7, solid=False); m.tube([(0, .010, -.120), (0, .017, -.172)], [.0022, .0013], '#a9824f', DEAD, 7, solid=False)          # mast, boom, bowsprit
    def sail(A, B, C, belly, col):                           # A foot at the mast, B its head, C the free corner
        A, B, C = map(np.array, (A, B, C)); f = lambda u, v: (A + (C - A) * u[..., None]) * (1 - v[..., None]) + B * v[..., None] + np.array([1., 0, 0]) * (belly * np.sin(u * math.pi) * np.sin(np.clip(v * 1.25, 0, 1) * math.pi))[..., None]
        cloth = lambda V: rgb(col) * (.88 + .20 * fbm(V * 38, 3) - .16 * (np.abs(((V[..., 1] - .03) * 30) % 1 - .5) < .035))[..., None]; m.grid(f, 14, 16, cloth, CLOTH, True, solid=False); q = np.linspace(0, 1, 17); [m.tube(f(k, v), .0007, '#8f7d5c', CLOTH, 4, solid=False) for k, v in ((q * 0 + 1, q), (q, q * 0))]
    sail((0, .044, -.006), (0, .182, -.008), (.003, .040, .096), .011, '#e9dfc3'); sail((0, .024, -.020), (0, .150, -.013), (.001, .018, -.160), .008, '#c96a4a')
    for p in (((0, .188, -.010), (0, .017, -.171)), ((0, .186, -.010), (.036, .011, .010)), ((0, .186, -.010), (-.036, .011, .010))): m.tube(p, .0006, '#4a3a28', CLOTH, 4, solid=False)
    m.box((.004, .034, .046), '#5a4a3c', PLAIN, .001, pos=(0, -.050, .010), fine=True, solid=False)          # a lead keel, so it stands up again

def pebble(m, seed, a, b, h, c):
    r = dice(seed); w = r.uniform(0, 9, 3)
    def f(u, v): d = np.stack([np.sin(v * math.pi) * np.cos(u * TAU), -np.cos(v * math.pi), np.sin(v * math.pi) * np.sin(u * TAU)], -1); k = 1 + .30 * (fbm(d * 1.1 + w, 2) - .5) + .06 * (fbm(d * 5 + w, 2) - .5); y = np.sign(d[..., 1]) * np.abs(d[..., 1]) ** .62; e = np.sqrt(np.maximum(1 - d[..., 1] ** 2, 0)) ** .55; q = np.sqrt(np.maximum(d[..., 0] ** 2 + d[..., 2] ** 2, 1e-12)); return np.stack([d[..., 0] / q * e * a * k, y * h * (.92 + .16 * k), d[..., 2] / q * e * b * k], -1)
    vein = lambda V: rgb(c) * (.74 + .46 * fbm(V * 50 + w, 3))[..., None] * (1 + .75 * np.clip(1 - np.abs(V[..., 0] * .8 + V[..., 2] * .5 - .008 + .010 * (fbm(V * 40, 2) - .5)) / .0022, 0, 1))[..., None]
    m.grid(f, 34, 22, vein, STONE, solid=False); pr.point_out(m, (0, 0, 0))
def stone1(m): pebble(m, 3, .040, .032, .0085, '#77797c')
def stone2(m): pebble(m, 8, .034, .036, .0095, '#8d7f70')
def stone3(m): pebble(m, 14, .045, .034, .0080, '#5d6468')

def shard(m, c, kind):
    P = np.array([(-.016, 0, -.010), (.014, 0, -.013), (.019, 0, .006), (-.004, 0, .017)]); n = [(0, 1., 0)] * 3
    for y, s in ((.0014, 1), (-.0014, -1)): m.tris([[P[0] + (0, y, 0), P[1] + (0, y, 0), P[2] + (0, y, 0)], [P[0] + (0, y, 0), P[2] + (0, y, 0), P[3] + (0, y, 0)]], [[(0, s, 0)] * 3] * 2, c, kind, solid=False)
    for i in range(4): a, b = P[i], P[(i + 1) % 4]; w = norm(np.cross(b - a, (0, 1., 0))); m.quad(a - (0, .0014, 0), b - (0, .0014, 0), b + (0, .0014, 0), a + (0, .0014, 0), np.asarray(rgb(c)) * 1.35, kind, -w if (w @ (a + b)) < 0 else w, solid=False)
def shard_g(m): shard(m, '#3f7a52', GLASSY)
def shard_b(m): shard(m, '#8a5628', GLASSY)
def shard_w(m): shard(m, '#e6decb', PLAIN)

ALL = [bottle, flask, balsam, cup, cup2, dish, can1, can2, loaftin, spoon, novel, novel2, redball, yacht, stone1, stone2, stone3]
BITS = [shard_g, shard_b, shard_w]
