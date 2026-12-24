"""Everything that moves: the boat, the gun, the hands, the Herons and what people
asked for. Each part is its own mesh with its origin where it turns or is held.
Forward is -z. Usage: cd tools && python3 things.py ../build/things.bin"""
import sys, math
import numpy as np
from multiprocessing import Pool
from kit import *
from town import hull
import props as pr

IRON, IRON2, BRASS, RED, ENAM = '#3b4247', '#59636a', '#c9973f', '#b8322a', '#efe6d0'
PARTS = {}
def part(f): PARTS[f.__name__] = f; return f
def sweep(m, pts, r, c, k=METAL, seg=10, **q):
    pts = np.asarray(pts, float); r = np.broadcast_to(np.asarray(r, float), len(pts))
    if 2 < len(pts) < 12:                                  # a curve through the points, not a bent wire
        X = np.c_[pts, r]; X = np.vstack([2 * X[0] - X[1], X, 2 * X[-1] - X[-2]]); out = []
        for i in range(1, len(X) - 2):
            a, b, c_, d = X[i - 1:i + 3]
            for t in np.arange(5) / 5: out.append(.5 * (2 * b + (c_ - a) * t + (2 * a - 5 * b + 4 * c_ - d) * t * t + (3 * b - a - 3 * c_ + d) * t ** 3))
        X = np.vstack(out + [X[-2]]); pts, r = X[:, :3], np.maximum(X[:, 3], 1e-4)
    m.tube(pts, r, c, k, max(seg, 14) if len(pts) > 2 else seg, **q)
FINE = {'gun_frame', 'gun_barrel', 'palm', 'finger_a', 'finger_b', 'finger_c', 'thumb_a', 'thumb_b', 'cornet', 'bell', 'cartridge', 'lantern', 'holster', 'ironcat'}      # seen from 30 cm
def ring(r, n=25, plane='xz', c=(0, 0, 0), a0=0, a1=360):
    a = np.radians(np.linspace(a0, a1, n)); z = a * 0
    P = dict(xz=(r * np.cos(a), z, r * np.sin(a)), xy=(r * np.cos(a), r * np.sin(a), z), yz=(z, r * np.cos(a), r * np.sin(a)))[plane]
    return np.stack(P, -1) + c
def blob(m, start, amp, f, seed=0):
    m.warp(lambda p: p + (np.stack([fbm(p * f + seed + i * 9, 2) for i in range(3)], 1) - .5) * amp, start)


# ---- the boat ----
@part
def boat(m):
    rng = np.random.default_rng(2); L, B, H = 5.8, 2.15, .72
    with m.at(yaw=180): hull(m, L, B, H, BLUE, rng, CREAM)
    for i in range(7): pr.plank(m, (.200, .032, 3.7 - .55 * abs(i - 3)), WOODL, (-.63 + i * .21, .24, 0), rng, .006, .12, solid=None)
    for z in (-1.0, .0, 1.0): m.box((1.35, .05, .07), WOODD, WOOD, .008, pos=(0, .20, z), solid=False)
    for x, z in ((.98, 1.0), (.98, -1.15)):                       # the two iron fairleads the rope runs through
        m.box((.10, .035, .30), IRON, METAL, .008, pos=(x, .80, z), fine=True, solid=False)
        with m.at((x, .96, z), pitch=90): m.lathe([(.070, -.028), (.085, -.034), (.104, -.020), (.104, .020), (.085, .034), (.070, .028), (.066, 0), (.070, -.028)], IRON, METAL, 26)
        sweep(m, [(x - .055, .815, z), (x - .045, .845, z), (x - .035, .868, z)], .020, IRON, seg=8); sweep(m, [(x + .055, .815, z), (x + .045, .845, z), (x + .035, .868, z)], .020, IRON, seg=8)
        for q in (-.11, .11): pr.nail(m, (x, .818, z + q), 1, 1, .011)
    with m.at((-.6, .24, 1.35)):                                  # the lantern post
        pr.turned(m, [(.052, 0), (.052, .10), (.044, .14), (.040, 1.62), (.050, 1.66), (.050, 1.72), (.036, 1.76), (.030, 1.80), (0, 1.82)], WOODC, 14); m.lathe([(.046, .52), (.052, .52), (.052, .57), (.046, .57)], IRON, METAL, 14, solid=False)
    sweep(m, [(-.6, 1.95, 1.35), (-.57, 2.05, 1.35), (-.46, 2.095, 1.35), (-.34, 2.06, 1.35), (-.285, 1.99, 1.35), (-.30, 1.955, 1.35)], [.017, .016, .015, .013, .011, .008], IRON, seg=9); sweep(m, [(-.565, 1.80, 1.35), (-.50, 1.90, 1.35), (-.44, 2.085, 1.35)], .009, IRON, seg=7)
    with m.at((-.32, .256, -1.2)):                                # a locker, lid on iron hinges
        for y in range(2):
            for s in (-1, 1): pr.plank(m, (.56, .142, .022), WOODC, (0, .075 + y * .147, s * .189), rng, .005, .08, solid=False); pr.plank(m, (.022, .142, .356), WOODC, (s * .269, .075 + y * .147, 0), rng, .005, .08, solid=False)
        m.box((.56, .3, .4), WOODC, WOOD, pos=(0, .15, 0)); pr.drop(m)
        for i in range(3): pr.plank(m, (.62, .026, .150), WOODL, (0, .313, -.153 + i * .153), rng, .006, .1, solid=False)
        for x in (-.18, .18): m.box((.035, .006, .34), IRON, METAL, .002, pos=(x, .329, -.03), solid=False); [pr.nail(m, (x, .332, z_), 1, 1, .007) for z_ in (-.16, -.04, .10)]
        m.box((.075, .095, .010), BRASS, METAL, .003, pos=(0, .215, .204), fine=True, solid=False); m.box((.012, .03, .004), '#1c1a17', PLAIN, 0, pos=(0, .205, .211), solid=False); sweep(m, [(-.03, .255, .21), (-.028, .225, .222), (0, .212, .226), (.028, .225, .222), (.03, .255, .21)], .005, BRASS, seg=7)
    with m.at((.34, .256, -1.35)): pr.ropecoil(m, .22, 6, .019, rng)
    with m.at((.50, .256, .62)): pr.bucket(m, rng)
    for s in (-1, 1):                                             # knees under the middle seat, and an oar down each side
        sweep(m, [(s * .52, .40, .30), (s * .66, .43, .30), (s * .78, .52, .30), (s * .84, .64, .30)], [.026, .030, .026, .016], WOODC, WOOD, 7, solid=False)
    m.box((.50, .035, .34), CREAM, CLOTH, .014, pos=(0, .488, .02), fine=True, solid=False); [m.box((.505, .004, .016), RED, CLOTH, 0, pos=(0, .5065, -.10 + i * .24), solid=False) for i in (0, 1)]
    for s in (-1, 1):                                               # posts at the stern that the gangplank hangs from
        with m.at((s * .45, .45, 2.42)): pr.turned(m, [(.044, 0), (.044, .06), (.036, .09), (.033, 1.20), (.046, 1.23), (.046, 1.27), (.030, 1.31), (0, 1.32)], WOODC, 14)
    for z, y, w in ((1.72, .42, 1.1), (2.28, .60, .95)): [pr.plank(m, (w, .034, .160), WOODL, (0, y, z - .167 + i_ * .167), rng, .007, .12) for i_ in range(3)]; m.box((w - .06, .12, .04), WOODC, WOOD, .01, pos=(0, y - .07, z - .22), fine=True)

@part
def plank(m):       # hinged at the stern, hangs towards +z
    rng = np.random.default_rng(6)
    for i in range(3): pr.plank(m, (.245, .040, 2.6), WOODL, (-.25 + i * .25, 0, 1.3), rng, .007, .15)
    for i in range(8): pr.plank(m, (.70, .026, .050), WOODC, (0, .033, .2 + i * .32), rng, .006, .1, solid=False); [pr.nail(m, (x, .047, .2 + i * .32), 1, 1, .008) for x in (-.27, 0, .27)]
    for z in (.10, 2.50): m.box((.76, .010, .07), IRON, METAL, .003, pos=(0, .024, z), solid=False)

@part
def buoy(m):
    m.lathe([(0, -.5), (.3, -.42), (.48, -.1), (.5, .1), (.3, .45), (.1, .62), (.09, .8), (0, .82)], RED, METAL, 16)
    m.lathe([(.505, -.04), (.51, .06), (.47, .16)], CREAM, METAL, 16); sweep(m, ring(.12, 15, 'xy', (0, .92, 0)), .03, IRON, seg=7)

@part
def lantern(m):     # held by the bail; origin at the top of it
    y = -.30
    m.lathe([(0, y - .13), (.095, y - .13), (.1, y - .1), (.085, y - .06), (.05, y - .045)], GREEN, METAL, 14)
    m.lathe([(.05, y - .045), (.078, y + .02), (.075, y + .08), (.05, y + .125)], '#ffe2a8', GLASS, 14)
    m.lathe([(.055, y + .12), (.09, y + .13), (.06, y + .17), (.035, y + .19), (.03, y + .215), (0, y + .22)], GREEN, METAL, 14)
    for a in range(4): q = math.radians(a * 90 + 45); sweep(m, [(.055 * math.cos(q), y - .05, .055 * math.sin(q)), (.088 * math.cos(q), y + .03, .088 * math.sin(q)), (.058 * math.cos(q), y + .13, .058 * math.sin(q))], .005, IRON, seg=5)
    sweep(m, [(-.09, y + .1, 0), (-.105, y + .2, 0), (-.06, -.02, 0), (0, 0, 0), (.06, -.02, 0), (.105, y + .2, 0), (.09, y + .1, 0)], .006, IRON, seg=6)
@part
def flame(m): m.lathe([(0, -.335), (.018, -.315), (.012, -.28), (0, -.25)], '#ffc978', GLOW, 8)


# ---- the revolver: origin where the palm closes, barrel along -z ----
Y = .078                       # bore height over the palm
@part
def gun_frame(m):
    pts = [(0, -.085, .042), (0, -.055, .03), (0, -.02, .016), (0, .018, .012), (0, .045, .02)]      # the grip, fat at the heel
    j = len(m.P); sweep(m, pts, [.024, .0235, .021, .0195, .017], '#8a4b2c', WOOD, 14, flat=1.0); m.warp(lambda p: p * (1.0, 1, 1) + np.stack([p[:, 0] * -.12, p[:, 1] * 0, (p[:, 2] - .02) * .18], 1), j)
    m.lathe([(0, 0)], IRON) if False else None
    with m.at((0, -.09, .044), pitch=-18): m.lathe([(0, -.008), (.022, -.008), (.0275, -.002), (.0275, .006), (.024, .011), (0, .011)], BRASS, METAL, 14)
    j = len(m.P); m.ball(.03, IRON, METAL, (0, 0, 0), 1, 18, 12); m.warp(lambda p: p * (.43, .95, .95) + (0, .06, .018), j)
    with m.at((0, Y, -.004), pitch=-90): m.lathe([(0, -.012), (.02, -.012), (.0275, -.004), (.0275, .002), (0, .002)], IRON, METAL, 24)
    sweep(m, [(0, .05, .012), (0, .04, -.02), (0, .036, -.06), (0, .036, -.108)], [.016, .0125, .0115, .0125], IRON, seg=14)
    with m.at((0, .046, .004), roll=90): m.lathe([(0, -.0142), (.017, -.0142), (.017, .0142), (0, .0142)], IRON2, METAL, 20); m.lathe([(0, -.015), (.004, -.015), (.004, .015), (0, .015)], BRASS, METAL, 10)
    with m.at((0, .034, -.108), roll=90): m.lathe([(0, -.018), (.0085, -.018), (.0085, .018), (0, .018)], BRASS, METAL, 12)
    sweep(m, [(0, .024, -.012), (0, -.004, -.018), (0, -.012, -.036), (0, -.004, -.056), (0, .024, -.064)], .0035, BRASS, seg=7)
@part
def gun_barrel(m):             # turns about the hinge: origin at the hinge pin
    o = Y - .034
    with m.at((0, o, 0), pitch=-90):
        m.lathe([(.0072, .118), (.0145, .118), (.0155, .11), (.0145, .102), (.0135, .0), (.018, -.012), (.018, -.024), (0, -.024)], IRON, METAL, 16); m.lathe([(0, .1185), (.0072, .1185)][::-1], '#0b0c0d', PLAIN, 12)
    sweep(m, [(0, o + .017, -.112), (0, o + .019, -.02), (0, o + .031, .012), (0, o + .031, .085), (0, o + .024, .1), (0, o + .004, .1025)], [.0045, .005, .0075, .0075, .007, .006], IRON, seg=12)
    m.box((.0045, .014, .02), BRASS, METAL, .001, pos=(0, o + .028, -.1)); 
    for s in (-1, 1): m.box((.005, .012, .008), IRON2, METAL, .001, pos=(s * .006, o + .039, .09))
    sweep(m, [(0, .0, .002), (0, o - .024, -.012), (0, o - .017, -.05), (0, o - .012, -.095)], [.0105, .009, .007, .004], IRON, seg=12)
@part
def gun_cylinder(m):           # axis along z, origin at its middle
    with m.at(pitch=-90):
        n = 48; a = np.linspace(0, 2 * np.pi, n + 1)
        R = .0255 - .0032 * np.clip(np.cos(a * 6), 0, 1) ** 1.5
        for i in range(n):
            P = lambda k, y, s=1.0: (R[k] * s * math.cos(a[k]), y, R[k] * s * math.sin(a[k]))
            nn = [(math.cos(a[k]), 0, math.sin(a[k])) for k in (i, i, i + 1, i + 1)]
            m.tris([[P(i, -.026), P(i, .026), P(i + 1, .026)], [P(i, -.026), P(i + 1, .026), P(i + 1, -.026)]], [[nn[0], nn[1], nn[2]], [nn[0], nn[2], nn[3]]], IRON2, METAL)
            for y, s in ((-.026, -1), (.026, 1)): m.tris([[P(i, y), P(i + 1, y), (0, y, 0)]], [[(0, s, 0)] * 3], IRON, METAL)
    for i in range(6):                                          # dark chambers on the back face
        q = math.radians(i * 60 + 30); m.box((0, 0, 0), IRON) if False else None
        with m.at((.0155 * math.cos(q), .0155 * math.sin(q), .0262), pitch=90): m.lathe([(.0062, .0002), (0, .0002)], '#0b0c0d', PLAIN, 12)
@part
def gun_hammer(m):
    sweep(m, [(0, 0, 0), (0, .018, .004), (0, .03, .016)], [.006, .005, .0035], IRON2, seg=8); m.box((.012, .004, .012), BRASS, METAL, .001, pos=(0, .031, .017))
@part
def gun_trigger(m): sweep(m, [(0, 0, 0), (0, -.012, -.003), (0, -.026, .004)], [.0045, .004, .003], BRASS, seg=7)
@part
def cartridge(m):              # nose along -z
    with m.at(pitch=-90): m.lathe([(0, -.018), (.0072, -.018), (.0072, -.0155), (.0058, -.0145), (.0058, .006)], BRASS, METAL, 12); m.lathe([(.0056, .006), (.0052, .013), (.003, .018), (0, .019)], '#8f8a86', METAL, 12)
@part
def casing(m):
    with m.at(pitch=-90): m.lathe([(0, -.018), (.0072, -.018), (.0072, -.0155), (.0058, -.0145), (.0058, .008), (.0048, .008), (.0048, -.01), (0, -.01)], BRASS, METAL, 10)
@part
def cartridge_box(m):
    m.box((.13, .055, .09), RED, CLOTH, .004, pos=(0, .0275, 0)); m.box((.132, .02, .092), CREAM, CLOTH, .002, pos=(0, .03, 0))
    for i in range(5):
        for j in range(3):
            with m.at((-.048 + i * .024, .062, -.026 + j * .026), pitch=-90): m.lathe([(0, .0)], BRASS) if False else None
            with m.at((-.048 + i * .024, .055, -.026 + j * .026)): m.lathe([(.0072, 0), (.0072, .008), (0, .008)], BRASS, METAL, 10)
@part
def holster(m):                # worn on the right hip; origin at the mouth, gun muzzle down
    j = len(m.P); m.lathe([(.024, -.19), (.03, -.17), (.036, -.06), (.043, .0), (.047, .012), (.04, .012), (.036, 0), (.028, -.16), (0, -.17)], '#7a4526', CLOTH, 18); m.warp(lambda p: p * (.62, 1, 1.25), j)
    m.box((.012, .1, .08), '#69391f', CLOTH, .004, pos=(-.03, .05, 0)); m.box((.03, .02, .1), BRASS, METAL, .004, pos=(-.03, .03, 0)) if False else None


# ---- gloves (right hand; the left is mirrored). Fingers point along -z, palm faces -x ----
GLOVE, CUFF = '#d6a24c', '#7a4526'
@part
def palm(m):
    j = len(m.P); m.ball(.05, GLOVE, CLOTH, (0, 0, 0), 1, 22, 14)
    def shape(p):
        q = p / .05; w = np.stack([np.sign(q[:, i]) * np.abs(q[:, i]) ** .62 for i in range(3)], 1)
        o = np.stack([w[:, 0] * .0165, w[:, 1] * .042, w[:, 2] * .049], 1)
        o[:, 0] -= .010 * np.exp(-((o[:, 1] - .03) ** 2 / .0003 + (o[:, 2] - .012) ** 2 / .0009)) * (o[:, 0] < 0)      # the ball of the thumb
        o[:, 1] *= 1 - .16 * np.clip(o[:, 2] / .049, 0, 1); return o
    m.warp(shape, j)
    with m.at((0, 0, .05), pitch=90): 
        j = len(m.P); m.lathe([(.031, -.012), (.034, 0), (.036, .05), (.041, .075), (.043, .08), (.038, .08), (.036, .075)], CUFF, CLOTH, 20); m.lathe([(.036, .06), (.0375, .09), (.043, .15), (.046, .20), (.043, .215), (.03, .225), (0, .228)], '#2f4a5c', CLOTH, 20); m.lathe([(.0375, .058), (.041, .061), (.0395, .067)], MUST, CLOTH, 20); m.warp(lambda p: p * (.8, 1, 1) + (0, 0, 0), j)
    for k in range(3): sweep(m, [(.0172, -.02 + k * .02, .02), (.0186, -.02 + k * .021, -.005), (.0178, -.02 + k * .022, -.03)], .0013, CUFF, CLOTH, 5)
def _seg(m, r0, r1, L, tip=False):
    a = [(r0 * math.sin(t), -r0 * math.cos(t)) for t in np.linspace(.01, 1.45, 5)]
    b = [(r1 * math.cos(t), L + r1 * math.sin(t)) for t in np.linspace(.1, 1.57, 6)]
    with m.at(pitch=-90): m.lathe(a + b, GLOVE, CLOTH, 14, crease=80)
    if not tip: 
        with m.at((0, 0, 0), pitch=-90): m.lathe([(r0 * 1.005, -.002), (r0 * 1.05, 0), (r0 * 1.005, .002)], '#b98638', CLOTH, 14)
@part
def finger_a(m): _seg(m, .0108, .0100, .040)
@part
def finger_b(m): _seg(m, .0100, .0093, .025)
@part
def finger_c(m): _seg(m, .0093, .0080, .019, True)
@part
def thumb_a(m): _seg(m, .0135, .0118, .036)
@part
def thumb_b(m): _seg(m, .0118, .0092, .025, True)
@part
def belt(m):                   # hangs round where your hips would be
    r = np.array([(.185 * math.cos(a), .135 * math.sin(a)) for a in np.linspace(0, 2 * np.pi, 49)])
    f = lambda u, v: np.stack([np.interp(u, np.linspace(0, 1, 49), r[:, 0]), .024 - v * .048, np.interp(u, np.linspace(0, 1, 49), r[:, 1])], -1)
    m.grid(f, 48, 1, '#6a3f22', CLOTH, True); m.grid(lambda u, v: f(u, v) * (.965, 1, .955), 48, 1, '#4d2d18', CLOTH, True)
    m.grid(lambda u, v: np.stack([np.interp(u, np.linspace(0, 1, 49), r[:, 0]) * (.965 + .035 * v), v * 0 + .024, np.interp(u, np.linspace(0, 1, 49), r[:, 1]) * (.955 + .045 * v)], -1), 48, 1, '#8a5a34', CLOTH, True)
    m.box((.05, .058, .008), BRASS, METAL, .002, pos=(-.045, 0, -.134)); m.box((.03, .036, .010), '#4d2d18', CLOTH, .001, pos=(-.045, 0, -.134))
@part
def satchel(m):                # on the left hip; origin at the middle of its open mouth
    m.box((.1, .24, .3), '#8a5a34', CLOTH, .03, pos=(0, -.13, 0)); m.box((.085, .02, .27), '#2a1c12', CLOTH, .004, pos=(0, -.004, 0)); m.box((.018, .15, .27), '#754a2a', CLOTH, .008, pos=(-.056, -.09, 0))
    for z in (-.07, .07): m.box((.008, .1, .02), CUFF, CLOTH, .002, pos=(-.069, -.12, z)); m.box((.01, .026, .028), BRASS, METAL, .002, pos=(-.072, -.16, z))


# ---- what people asked for ----
@part
def tin(m):                    # recipe tin, held round the middle
    m.box((.17, .085, .115), '#d8573f', METAL, .012); m.box((.178, .03, .123), CREAM, METAL, .01, pos=(0, .043, 0)); m.box((.10, .042, .002), CREAM, METAL, .0005, pos=(0, -.012, .0582))
    for i in range(5): a = i * 1.2566; m.ball(.011, MUST, METAL, (.024 * math.cos(a), .058, .024 * math.sin(a)), .35, 8, 4)
    m.ball(.012, RED, METAL, (0, .059, 0), .5, 8, 4); m.box((.03, .02, .006), BRASS, METAL, .002, pos=(0, .03, .062))
@part
def bell(m):                   # school hand bell, held by the handle
    m.lathe([(0, .055), (.012, .054), (.016, .04), (.012, .01), (.015, -.03), (.011, -.055), (.016, -.06), (.016, -.066), (0, -.066)], '#7c3f26', WOOD, 14)
    m.lathe([(0, -.064), (.02, -.068), (.034, -.082), (.04, -.11), (.047, -.145), (.064, -.168), (.066, -.174), (.06, -.174), (.04, -.14), (.03, -.09), (0, -.08)], BRASS, METAL, 24)
    sweep(m, [(0, -.08, 0), (0, -.16, 0)], .003, IRON, seg=5); m.ball(.011, IRON, METAL, (0, -.163, 0))
@part
def clock(m):                  # mantel clock
    m.box((.24, .03, .11), WOODC, WOOD, .008, pos=(0, -.115, 0)); m.box((.2, .16, .09), '#8a4b2c', WOOD, .01, pos=(0, -.03, 0))
    P = [(.1 * math.cos(t), .05 + .062 * math.sin(t)) for t in np.linspace(0, math.pi, 13)]
    for (x0, y0), (x1, y1) in zip(P, P[1:]):
        nn = ((x0 + x1) / 2, (y0 + y1) / 2 - .05, 0); m.quad((x0, y0, .045), (x1, y1, .045), (x1, y1, -.045), (x0, y0, -.045), '#8a4b2c', WOOD, nn)
        for z, s in ((.045, 1), (-.045, -1)): m.tris([[(x0, y0, z), (x1, y1, z), (0, .049, z)]], [[(0, 0, s)] * 3], '#8a4b2c', WOOD)
    with m.at((0, .0, .046), pitch=90):
        m.lathe([(0, .004), (.068, .004), (.07, .010), (.078, .010), (.08, 0)], BRASS, METAL, 28); m.lathe([(.067, .0055), (0, .0055)], ENAM, PLAIN, 28)
        for i in range(12): a = i * math.pi / 6; m.box((.003, .001, .012 if i % 3 == 0 else .007), IRON, PLAIN, 0, pos=(.057 * math.sin(a), .0062, -.057 * math.cos(a)))
        for an, l in ((-50, .036), (62, .054)):
            with m.at((0, .007, 0), yaw=an): m.box((.004, .001, l), IRON, PLAIN, 0, pos=(0, 0, -l / 2))
    for s in (-1, 1): m.lathe([(0, 0)], BRASS) if False else None; m.ball(.012, BRASS, METAL, (s * .105, -.135, .035)); m.ball(.012, BRASS, METAL, (s * .105, -.135, -.035))
@part
def cornet(m):                 # held at the valves; mouthpiece towards the player (+z)
    r = .0065
    sweep(m, [(0, .0, .19), (0, 0, .1), (0, 0, -.06), (0, -.005, -.1), (0, -.035, -.115), (0, -.065, -.1), (0, -.07, -.05), (0, -.07, .06), (0, -.066, .1), (0, -.04, .118), (0, -.012, .1), (.0, -.006, .06)], r, BRASS, seg=10)
    with m.at((0, 0, -.05), pitch=-90): m.lathe([(r, 0), (.009, .06), (.013, .11), (.024, .16), (.044, .195), (.06, .21), (.061, .214), (.056, .212), (.02, .15), (0, .1)], BRASS, METAL, 26)
    with m.at((0, 0, .19), pitch=90): m.lathe([(.005, 0), (.0055, .03), (.012, .045), (.0135, .05), (.009, .05), (0, .036)], '#d8d4c8', METAL, 14)
    for i in range(3):
        with m.at((0, -.035, -.028 + i * .028)): m.lathe([(0, -.05), (.0115, -.05), (.0125, -.045), (.0125, .045), (.0115, .05), (.004, .05), (.004, .066), (.009, .067), (.009, .071), (0, .072)], BRASS, METAL, 14)
@part
def ironcat(m):                # a sitting cat, 30 cm, black iron, one ear chipped
    j = len(m.P); m.lathe([(0, -.15), (.085, -.15), (.09, -.13), (.082, -.06), (.06, .02), (.042, .06), (.03, .075), (0, .08)], '#2d3135', METAL, 18); m.warp(lambda p: p * (.86, 1, 1.12) + np.stack([p[:, 0] * 0, p[:, 1] * 0, -np.clip(p[:, 1] + .02, 0, 1) * .25], 1), j)
    m.ball(.05, '#2d3135', METAL, (0, .105, -.028), .9, 16, 10)
    for s in (-1, 1): 
        m.tris(*(lambda a, b, c, d: ([[a, b, c], [b, d, c], [d, a, c]], [[np.cross(np.subtract(b, a), np.subtract(c, a))] * 3, [np.cross(np.subtract(d, b), np.subtract(c, b))] * 3, [np.cross(np.subtract(a, d), np.subtract(c, d))] * 3]))((s * .012, .14, -.045), (s * .046, .125, -.045), (s * .037, .185 if s > 0 else .172, -.03), (s * .03, .13, -.01)), '#2d3135', METAL) if s > 0 else m.tris(*(lambda a, b, c, d: ([[b, a, c], [d, b, c], [a, d, c]], [[np.cross(np.subtract(a, b), np.subtract(c, b))] * 3, [np.cross(np.subtract(b, d), np.subtract(c, d))] * 3, [np.cross(np.subtract(d, a), np.subtract(c, a))] * 3]))((s * .012, .14, -.045), (s * .046, .125, -.045), (s * .037, .168, -.03), (s * .03, .13, -.01)), '#2d3135', METAL)
        m.ball(.0065, '#e9d36b', METAL, (s * .02, .115, -.0715), 1, 8, 5); sweep(m, [(s * .032, -.02, -.07), (s * .034, -.09, -.095), (s * .034, -.142, -.1)], [.02, .017, .02], '#2d3135', seg=10)
    m.ball(.008, '#c08078', METAL, (0, .1, -.076), .8, 8, 5); sweep(m, [(.04, -.14, .09), (.1, -.142, .06), (.11, -.142, -.02), (.08, -.142, -.07)], [.016, .015, .014, .009], '#2d3135', seg=9)
@part
def letter(m): m.box((.15, .21, .0012), CREAM, PLAIN, 0)


# ---- the Heron: about six metres to the lamp ----
STEEL, MUD = '#5f7889', '#6d614c'
def bar(m, a, b, r, c=IRON, seg=5): m.tube([a, b], r, c, METAL, seg, solid=False)
def bolts(m, n, R, y, r=.012, c=IRON, a0=0.0):               # a ring of bolt heads facing +y
    for i in range(n):
        a = a0 + i * 6.28318 / n
        with m.at((R * math.cos(a), y, R * math.sin(a))): m.lathe([(r, 0), (r, r * .8), (0, r)], c, METAL, 6, solid=False)
def drum(m, r, w, c, cap, n=6):                              # a joint pin along x, capped and bolted
    with m.at(roll=90):
        m.lathe([(0, -w), (r * .55, -w), (r * .62, -w * .90), (r, -w * .86), (r, w * .86), (r * .62, w * .90), (r * .55, w), (0, w)], c, METAL, 18)
        for s in (-1, 1): m.lathe([(r * .5, s * w * 1.0), (r * .42, s * w * 1.12), (0, s * w * 1.18)][::s], cap, METAL, 14)
        bolts(m, n, r * .80, w * .86, .012, IRON2)
def lattice(m, y0, y1, w0, w1, n, c=IRON2, r=.013):          # four corner bars and the zigzag between them
    q = lambda t, sx, sz: (sx * (w0 + (w1 - w0) * t), y0 + (y1 - y0) * t, sz * (w0 + (w1 - w0) * t)); K = [(1, 1), (1, -1), (-1, -1), (-1, 1)]
    for k in K: bar(m, q(0, *k), q(1, *k), r * 1.35, c, 6)
    for i in range(n):
        for k in range(4): a, b = K[k], K[(k + 1) % 4]; (a, b) = (a, b) if (i + k) % 2 else (b, a); bar(m, q(i / n, *a), q((i + 1) / n, *b), r * .72, IRON, 4)
def ram(m, a, b, r, out=.55):                                # a hydraulic ram: brass-ringed barrel, bright rod, an eye each end
    a, b = np.array(a, float), np.array(b, float); c = a + (b - a) * out; bar(m, a, c, r, ENAM, 10); bar(m, c, b, r * .5, '#aab4b8', 8); d = (b - a) / np.linalg.norm(b - a)
    for p in (a + d * .03, c - d * .02): m.tube([p - d * .02, p + d * .02], r * 1.22, BRASS, METAL, 10, solid=False)
    for p in (a, b): m.ball(r * 1.05, IRON, METAL, tuple(p), seg=8, rings=6, solid=False)

@part
def h_body(m):                 # origin at the hips' centre
    rng = np.random.default_rng(8)
    def S(a, t, o=0.0):                                       # the hull: a round it from the right side up, t 0 front to 1 tail, o off the skin
        z = 2 * t - 1; q = np.sqrt(np.clip(1 - z * z, 0, 1)); w, h = .62 * (1 - .55 * t * t), .5 - .22 * t; return np.stack([np.cos(a) * (q * w + o), np.sin(a) * (q * h + o) + .14 * t * t + .05, z * 1.25 + .15], -1)
    j = len(m.P); m.grid(lambda u, v: S(u * 6.28318, .004 + v * .992), 28, 16, '#8c9396', METAL, solid=False); pr.point_out(m, (0, .08, .15))
    def plate(a0, a1, t0, t1, c, o0=.006, o1=.030, tip=.35, nu=5, nv=4, th=True):       # one lapped plate, its back edge round and standing proud
        def f(u, v): e = 1 - tip * (2 * np.abs(u - .5)) ** 2.4; return S(a0 + (a1 - a0) * u, t0 + (t1 - t0) * v * e, o0 + (o1 - o0) * v)
        k = len(m.P); m.grid(f, nu, nv, c, METAL, True, solid=False)
        q = (a0 + a1) / 2; n0 = np.array([math.cos(q), math.sin(q), 0]); m.tube([f(np.array(x), np.array(1.0)) for x in np.linspace(0, 1, 6)], .006, np.asarray(c) * .7, METAL, 4, solid=False)
        for x in (.22, .78): m.ball(.012, IRON2, METAL, tuple(f(np.array(x), np.array(.16)) + n0 * .004), seg=6, rings=4, solid=False)
    rows = np.linspace(.86, .10, 7)
    for r_, t in enumerate(rows):
        n = 11
        for i in range(n):
            a = -.75 + (i + .5 * (r_ % 2)) * (math.pi + 1.5) / n
            if a > math.pi + .75 - .3: continue
            plate(a, a + (math.pi + 1.5) / n * 1.06, t, min(t + .165, .985), rgb(ENAM) * rng.uniform(.84, 1.04))
    for t0, t1, c in ((.055, .115, RED), (.60, .632, RED)): m.grid(lambda u, v: S(u * 6.28318, t0 + (t1 - t0) * v, .036 + .012 * np.sin(v * 3.14)), 32, 3, c, METAL, True, solid=False)
    m.grid(lambda u, v: S(u * 6.28318, .002 + .06 * v, .012), 24, 3, IRON2, METAL, True, solid=False)                 # the iron nose ring under the neck
    for i in range(14): a = i * 6.28318 / 14; m.ball(.015, BRASS, METAL, tuple(S(np.array(a), np.array(.085), .046)), seg=6, rings=4, solid=False)
    for s in (-1, 1):                                         # folded wings: long steel feathers, black at the ends
        for k in range(6):
            a = .92 - k * .235; t = np.linspace(.20 + .028 * k, .84, 9); A = np.full(9, a if s > 0 else math.pi - a); P = S(A, t, .062 - .006 * k); d = P[-1] - P[-2]; d = d / np.linalg.norm(d); L = .62 - .07 * k + (.10 if k == 1 else 0); P = np.concatenate([P, [P[-1] + d * L * q - np.array([s * .05 * q, .10 * q * q, 0]) for q in (.35, .7, 1.0)]])
            T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1, keepdims=True); n = P - np.stack([P[:, 0] * 0, np.full(12, .08), P[:, 2]], 1); n -= T * (n * T).sum(1, keepdims=True); n /= np.linalg.norm(n, axis=1, keepdims=True); W = np.cross(n, T); w = np.interp(np.arange(12), [0, 2, 8, 10, 11], [.035, .095, .105, .080, .018])
            def f(u, v): i = np.round(v * 11).astype(int); x = (u - .5) * 2; return P[i] + W[i] * (x * w[i])[..., None] + n[i] * (.018 * (1 - x * x))[..., None]
            c = rgb(STEEL) * rng.uniform(.88, 1.1); m.grid(f, 4, 11, lambda V: np.where((V[..., 2:3] > 1.18 - .03 * k), rgb('#2c3338'), c), METAL, True, solid=False, flat=True); m.tube(P + n * .020, np.interp(np.arange(12), [0, 11], [.011, .005]), IRON2, METAL, 4, solid=False)
        with m.at(tuple(S(np.array(.34 if s > 0 else math.pi - .34), np.array(.24), .05)), roll=-90 * s + 20 * s): m.lathe([(.17, -.02), (.17, .02), (.13, .045), (.05, .055), (.05, .08), (0, .085)], IRON2, METAL, 20, solid=False); bolts(m, 7, .10, .048, .013, BRASS); m.lathe([(.174, -.005), (.182, .008), (.174, .02)], RED, METAL, 20, solid=False)
    with m.at((0, -.32, .05)):                                # the turret the legs hang from
        m.lathe([(0, -.2), (.20, -.2), (.22, -.17), (.34, -.17), (.44, -.1), (.46, .05), (.3, .12), (0, .12)], IRON, METAL, 28); m.lathe([(.465, -.06), (.478, -.02), (.465, .02)], BRASS, METAL, 28); m.lathe([(0, -.225), (.12, -.225), (.14, -.20)], '#2a2f33', METAL, 16, solid=False)
        with m.at(pitch=180): bolts(m, 12, .27, .17, .016, IRON2)
    for x, y, z in ((-.32, -.38, -.40), (.32, -.38, -.40), (0, -.38, .62)):              # a yoke at each hip
        o = np.array([x, 0, z - .05]); o = o / np.linalg.norm(o); e = np.array([o[2], 0, -o[0]])
        for q in (-1, 1): m.tube([np.array([x, y, z]) + e * .16 * q - o * .30 + (0, .10, 0), np.array([x, y, z]) + e * .185 * q + (0, .02, 0)], [.06, .075], IRON2, METAL, 8, solid=False)
    for q in (-.10, -.03, .04, .11): sweep(m, [(q, -.36, -.30), (q * 1.4, -.30, -.62), (q * 1.2, -.05, -1.02), (q * .8, .12, -1.10)], .014, [IRON, '#2a2f33', RED, IRON][int(q * 14.3 + 1.5)], CLOTH, 6)          # hoses up to the neck
    for k in range(5): a = 1.5708 + (k - 2) * .30; q = S(np.array(a), np.array(.90), .02); sweep(m, [tuple(q), tuple(q + (math.cos(a) * .05, .03, .30)), tuple(q + (math.cos(a) * .16, -.02 - .05 * abs(k - 2), .66 - .05 * abs(k - 2)))], [.03, .040, .008], STEEL if k % 2 else '#2c3338', seg=6)      # tail
    # a wicker creel on its back, for what it has picked up
    with m.at((0, .34, .34)):
        for i in range(18): a = i * 6.28318 / 18; m.tube([(.25 * math.cos(a), 0, .25 * math.sin(a)), (.355 * math.cos(a), .50, .355 * math.sin(a))], .011, '#8a6a3c', CLOTH, 4, solid=False)
        m.lathe([(0, .02), (.245, .02), (.345, .49)], '#6b5230', CLOTH, 18, solid=False); m.lathe([(.335, .49), (.235, .05), (0, .05)], '#5a4528', CLOTH, 18, solid=False)
        for k in range(9): y = .03 + k * .055; R = .25 + .21 * y; a = np.linspace(0, 6.28318, 37); m.tube(np.stack([(R + .012 * np.cos(a * 9 + k * math.pi)) * np.cos(a), a * 0 + y, (R + .012 * np.cos(a * 9 + k * math.pi)) * np.sin(a)], 1), .023, rgb('#a5814d') * rng.uniform(.85, 1.1), CLOTH, 5, solid=False)
        sweep(m, ring(.362, 25, 'xz', (0, .515, 0)), .026, '#b58f58', CLOTH, 7)
        for s in (-1, 1): sweep(m, [(s * .30, .30, -.12), (s * .44, .10, -.10), (s * .52, -.16, -.06)], .015, WOODD, CLOTH, 5)
@part
def h_neck(m):                 # one of five links, 0.42 long, along +y
    m.lathe([(.085, .0), (.085, .06)] + [(r, .06 + i * .030) for i, r in enumerate([.074, .092, .074, .092, .074, .092, .074, .092, .074])] + [(.085, .31), (.085, .42)], '#3a4146', CLOTH, 16, solid=False)
    m.lathe([(0, -.02), (.10, -.02), (.12, .01), (.12, .055), (.085, .07)], IRON2, METAL, 16); m.lathe([(.085, .32), (.105, .345), (.112, .40), (.10, .43), (0, .44)], IRON2, METAL, 16); m.lathe([(.122, .015), (.130, .03), (.122, .05)], BRASS, METAL, 16)
    for a in (.79, 2.36, 3.93, 5.50): bar(m, (.108 * math.cos(a), .04, .108 * math.sin(a)), (.108 * math.cos(a), .36, .108 * math.sin(a)), .010, '#aab4b8', 6)
    for s in (-1, 1):
        with m.at((s * .10, .03, 0), roll=-90 * s): m.lathe([(.045, 0), (.045, .03), (.02, .04), (0, .042)], RED if s > 0 else RED, METAL, 12, solid=False)
@part
def h_head(m):                 # a ship's lamp with a beak; looks along -z; origin at the back of the skull
    with m.at((0, .02, -.24), pitch=-90):
        m.lathe([(0, -.3), (.12, -.28), (.23, -.16), (.27, 0), (.28, .12), (.31, .15), (.31, .2), (.27, .21), (.25, .17), (.12, .02), (0, 0)], ENAM, METAL, 36); m.lathe([(.285, .1), (.297, .115), (.285, .13)], RED, METAL, 36)
        for y, R in ((-.255, .185), (-.215, .225), (-.175, .255), (-.135, .272)): m.lathe([(R - .06, y - .006), (R, y - .006), (R, y + .006), (R - .06, y + .006)], IRON2, METAL, 28, solid=False)           # fins to shed the lamp's heat
        bolts(m, 12, .290, .203, .011, BRASS)
    with m.at((0, .29, -.16)):                               # a vented chimney
        m.lathe([(.085, -.03), (.075, .05), (.095, .06), (.095, .075), (.05, .10), (0, .105)], IRON2, METAL, 16, solid=False); m.lathe([(.088, .0), (.094, .008), (.088, .016)], RED, METAL, 16, solid=False)
        for i in range(8): a = i * .785; m.box((.016, .032, .006), '#1c2023', PLAIN, 0, pos=(.079 * math.sin(a), .035, .079 * math.cos(a)), solid=False) if False else m.ball(.011, '#1c2023', PLAIN, (.077 * math.sin(a), .035, .077 * math.cos(a)), seg=5, rings=4, solid=False)
    for s, L, y in ((-1, 1.0, .42), (1, .82, .34), (0, .62, .30)): sweep(m, [(s * .05, .25, -.02), (s * .07, .33, .18), (s * .10, y, .18 + L * .5), (s * .14, y - .10, .18 + L)], [.016, .020, .015, .003], '#2c3338', seg=6)       # the crest: plumes of black spring steel
    for s in (-1, 1):
        with m.at((s * .27, .02, -.2), roll=-90 * s): m.lathe([(.085, -.03), (.085, .02), (.06, .035), (.06, .05), (0, .055)], BRASS, METAL, 18); bolts(m, 5, .070, .026, .008, IRON)
        sweep(m, [(s * .17, -.10, .0), (s * .20, -.17, -.16), (s * .10, -.21, -.29)], .022, IRON2, seg=7)          # what the jaws hang from
@part
def h_beak(m):                 # one jaw, hinged at the origin, along -z; the other is turned over
    j = len(m.P); m.tube([(0, .0, .02), (0, .01, -.4), (0, -.005, -.8), (0, -.035, -1.12)], [.07, .055, .032, .006], IRON, METAL, 10); m.warp(lambda p: p * (.7, 1, 1), j); sweep(m, [(0, .055, -.05), (0, .06, -.4), (0, .035, -.75)], .015, RED, seg=6)
@part
def h_eye(m):                  # the lens
    with m.at((0, .02, -.24), pitch=-90): m.lathe([(.245, .165), (.15, .2)], '#d8842c', GLOW, 24, crease=90); m.lathe([(.15, .2), (.08, .211), (0, .215)], '#ffffff', GLOW, 24, crease=90)
@part
def h_lid(m):                  # the upper lid; turns about x at its origin, the middle of the eye
    f = lambda R: lambda u, v: np.stack([R * np.cos(u * np.pi), R * np.sin(u * np.pi) * np.sin(v * 1.5), -R * np.sin(u * np.pi) * np.cos(v * 1.5)], -1)
    m.grid(f(.335), 22, 10, ENAM, METAL, True); j = m.N[-1]
    sweep(m, [(.337 * math.cos(a), 0, -.337 * math.sin(a)) for a in np.linspace(0, math.pi, 21)], .014, RED, seg=7)
@part
def h_eye_dead(m):
    with m.at((0, .02, -.24), pitch=-90): m.lathe([(.245, .165), (.14, .09), (0, .10)], '#1a1f22', GLASS, 24, flip=False); 
    for i in range(9): a = i * .7; m.tris([[(.24 * math.cos(a), .02 + .24 * math.sin(a), -.41), (.24 * math.cos(a + .4), .02 + .24 * math.sin(a + .4), -.41), (.13 * math.cos(a + .25), .02 + .13 * math.sin(a + .25), -.43)]], [[(0, 0, -1)] * 3], '#8fa3a8', GLASS)
@part
def h_thigh(m):                # 2.0 long, along -y
    drum(m, .15, .17, IRON2, BRASS); lattice(m, -.10, -1.86, .105, .060, 7); m.tube([(0, -.08, 0), (0, -1.88, 0)], [.036, .028], IRON, METAL, 8)
    for y, w in ((-.14, .122), (-.98, .098), (-1.84, .078)): m.box((w * 2, .05, w * 2), IRON2, METAL, .008, pos=(0, y, 0), solid=False)
    ram(m, (0, -.22, .15), (0, -1.70, .10), .042)
    m.box((.16, .30, .012), ENAM, METAL, .004, pos=(0, -.44, -.112), solid=False); m.box((.10, .05, .014), RED, METAL, .003, pos=(0, -.38, -.114), solid=False)           # a number plate, painted out
    sweep(m, [(.11, -.12, .02), (.15, -.5, .03), (.12, -1.2, .02), (.10, -1.90, .02)], .014, RED, CLOTH, 6)
@part
def h_shin(m):                 # 3.3 long, along -y; the knee is what to shoot
    m.ball(.165, RED, METAL, (0, 0, 0), 1, 22, 14); drum(m, .105, .20, BRASS, RED, 5)
    m.lathe([(.169, -.012), (.176, 0), (.169, .012)], IRON2, METAL, 22, solid=False)
    lattice(m, -.12, -1.42, .082, .040, 6, r=.011); m.tube([(0, -.10, 0), (0, -1.5, 0)], [.045, .032], IRON, METAL, 8)
    m.lathe([(0, -3.3), (.052, -3.29), (.056, -3.05), (.040, -2.9), (.036, -2.0), (.046, -1.50), (.060, -1.46), (.060, -1.38), (.03, -1.34)], IRON2, METAL, 14)
    m.lathe([(.058, -3.06), (.0425, -2.90), (.0385, -2.55), (.0375, -2.42)], MUD, STONE, 14, solid=False)                      # how deep the silt was
    ram(m, (0, -.16, .13), (0, -1.40, .055), .032)
    for y in (-1.70, -2.05, -2.30): m.lathe([(.040, y - .025), (.050, y - .022), (.050, y + .022), (.040, y + .025)], ENAM if y != -2.05 else RED, METAL, 14, solid=False)
    sweep(m, [(.09, -.10, 0), (.10, -.7, 0), (.06, -1.5, 0), (.052, -2.4, 0), (.06, -3.15, 0)], .010, '#2a2f33', CLOTH, 5)
    for i, (y, a) in enumerate(((-2.36, .4), (-2.42, 2.2), (-1.52, 4.0), (-2.40, 5.1))): x, z = .045 * math.cos(a), .045 * math.sin(a); m.tube([(x, y, z), (x * 1.7, y - .13, z * 1.7), (x * 1.5, y - .34, z * 1.5)], [.013, .010, .002], WEEDC, CLOTH, 4, solid=False)
@part
def h_foot(m):                 # three long toes, origin at the ankle, 0.18 up
    drum(m, .070, .085, IRON2, BRASS, 5); m.lathe([(0, -.10), (.075, -.10), (.10, -.06), (.085, -.02), (.05, .02)], IRON, METAL, 18)
    for a in (-90, 30, 150):
        with m.at(yaw=-a):                                    # along +x
            P = [np.array(q) for q in ((.05, -.055, 0), (.24, -.015, 0), (.44, -.105, 0), (.585, -.140, 0))]
            for i, (w, h) in enumerate(((.062, .056), (.052, .046), (.044, .036))):
                p, q = P[i], P[i + 1]; d = q - p; L = np.linalg.norm(d)
                with m.at((p + q) / 2, roll=math.degrees(math.atan2(d[1], d[0]))): m.box((L - .01, h, w), IRON2 if i % 2 else IRON, METAL, .010, solid=False, fine=True); m.box((L * .7, .012, w * .55), ENAM if i == 0 else BRASS if i == 1 else IRON2, METAL, .003, pos=(0, h / 2 + .003, 0), solid=False)
                with m.at(q, pitch=90): m.lathe([(0, -w * .72), (h * .62, -w * .72), (h * .62, w * .72), (0, w * .72)], BRASS, METAL, 12, solid=False)
            m.tube([(.59, -.140, 0), (.66, -.142, 0), (.735, -.172, 0)], [.026, .021, .003], '#c9c2b0', METAL, 8, solid=False)          # a worn claw
            m.box((.11, .022, .078), '#2a2f33', CLOTH, .008, pos=(.455, -.163, 0), solid=False); bar(m, (.07, .02, 0), (.40, -.055, 0), .009, '#aab4b8', 6)


# ---- small life ----
@part
def gull(m):
    j = len(m.P); m.ball(.1, '#f4f1e8', CLOTH, (0, 0, 0), 1, 10, 8); m.warp(lambda p: np.stack([p[:, 0] * .75, p[:, 1] * .7, p[:, 2] * 2.1], 1), j); m.ball(.05, '#f4f1e8', CLOTH, (0, .03, -.2), 1, 9, 6)
    m.tube([(0, .025, -.23), (0, .015, -.31)], [.018, .004], '#e2962f', PLAIN, 6); m.tris([[(-.04, 0, .15), (.04, 0, .15), (0, .0, .32)]], [[(0, 1, 0)] * 3], '#f4f1e8', CLOTH); m.tris([[(.07, 0, .32), (-.07, 0, .32), (0, 0, .12)]], [[(0, -1, 0)] * 3], '#d8d5cc', CLOTH)
@part
def gull_wing(m):              # hinged at the origin, reaching +x
    f = lambda u, v: np.stack([u * .62, .02 * np.sin(u * 3.1), (v - .45) * (.2 - .15 * u ** 2) + .10 * u * u - .02 * u], -1)
    col = lambda V: np.where(V[..., :1] > .5, rgb('#33383c'), rgb('#b9c0c4')); m.grid(f, 6, 2, col, CLOTH, True)
@part
def fish(m):
    j = len(m.P); m.ball(.06, '#9fb4b0', METAL, (0, 0, 0), 1, 12, 10); m.warp(lambda p: np.stack([p[:, 0] * .42, p[:, 1] * .85, p[:, 2] * 2.0], 1), j)
    for s in (1, -1): m.tris([[(0, 0, .1), (0, .05, .18), (0, -.05, .18)][::s]], [[(s, 0, 0)] * 3], '#7d9390', METAL); m.ball(.008, IRON, PLAIN, (s * .02, .012, -.085), 1, 6, 4)
@part
def paperboat(m):              # a floating lantern, for the last night
    m.box((.2, .03, .2), WOODL, WOOD, .008); 
    for s in range(4):
        with m.at((0, 0, 0), yaw=s * 90): m.quad((-.075, .015, .075), (.075, .015, .075), (.06, .2, .06), (-.06, .2, .06), '#ffb867', GLOW)


def one(n):
    m = Mesh()
    if n in FINE: turn = m.lathe; m.lathe = lambda prof, color, kind=PLAIN, seg=12, **q: turn(prof, color, kind, max(seg, 26), **q)
    PARTS[n](m); P, N, C, K, S, G = m.soup(); d = finish(m, Scene(P, C), 9.0, 48, 2e-5)
    d['bounce'] = np.full(len(d['bounce']), .10); d['col'] = np.concatenate(m.col).reshape(-1, 3) if n == 'boat' and m.col else np.zeros((0, 3))
    if n != 'boat': del d['col']
    return n, d

if __name__ == '__main__':
    only = sys.argv[2:] or list(PARTS)
    with Pool(4) as pool: res = dict(pool.map(one, only, chunksize=1))
    write(sys.argv[1], res); print(len(res), 'parts', sum(len(d['i']) for d in res.values()), 'tris')
