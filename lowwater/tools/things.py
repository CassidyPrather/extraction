"""Everything that moves: the boat, the gun, the hands, the Herons and what people
asked for. Each part is its own mesh with its origin where it turns or is held.
Forward is -z. Usage: cd tools && python3 things.py ../build/things.bin"""
import sys, math
import numpy as np
from multiprocessing import Pool
from kit import *
from town import hull
import props as pr
import glove as sculpted
from hand import SHEETS
from sculpt import *

IRON, IRON2, BRASS, RED, ENAM = '#3b4247', '#59636a', '#c9973f', '#b8322a', '#efe6d0'
PARTS = {}
def mix_(a, b, t): t = np.asarray(t)[..., None]; return a * (1 - t) + b * t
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
FINE = {'gun_frame', 'gun_barrel', 'glove', 'satchel', 'tin', 'clock', 'clock_hour', 'clock_minute', 'belt', 'cartridge_box', 'cartridge_head', 'casing', 'gun_cylinder', 'gun_hammer', 'gun_trigger', 'cornet', 'bell', 'cartridge', 'lantern', 'flame', 'holster', 'ironcat', *(f'letter{i}' for i in range(6))}      # seen from 30 cm
SOLID = ['tin', 'bell', 'clock', 'cornet', 'ironcat', 'gun_frame', 'lantern', 'cartridge_box', 'buoy']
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
    for i in range(7): pr.plank(m, (.200, .032, 3.7 - .55 * abs(i - 3)), rgb('#a59680') * (1.12, 1.0, .84, .70)[abs(i - 3)] * rng.uniform(.94, 1.05), (-.63 + i * .21, .24, 0), rng, .006, .12, solid=None, kind=DEAD)          # bottom boards, scrubbed pale where people stand
    for z in (-1.0, .0, 1.0): m.box((1.35, .05, .07), WOODD, WOOD, .008, pos=(0, .20, z), solid=False)
    for x, z in ((.98, 1.0), (.98, -1.15)):                       # the two iron fairleads the rope runs through
        m.box((.10, .035, .30), IRON, METAL, .008, pos=(x, .80, z), fine=True, solid=False)
        if z > 0: m.box((.125, .040, .36), WOODD, WOOD, .008, pos=(x, .765, z), fine=True, solid=False)          # a pad, where the gunwale has begun to fall away
        with m.at((x, .96, z), pitch=90): m.lathe([(.070, -.028), (.085, -.034), (.104, -.020), (.104, .020), (.085, .034), (.070, .028), (.066, 0), (.070, -.028)], IRON, METAL, 26)
        sweep(m, [(x - .055, .815, z), (x - .045, .845, z), (x - .035, .868, z)], .020, IRON, seg=8); sweep(m, [(x + .055, .815, z), (x + .045, .845, z), (x + .035, .868, z)], .020, IRON, seg=8)
        for q in (-.11, .11): pr.nail(m, (x, .818, z + q), 1, 1, .011)
    with m.at((-.6, .24, 1.35)):                                  # the lantern post
        pr.turned(m, [(.052, 0), (.052, .10), (.044, .14), (.040, 1.62), (.050, 1.66), (.050, 1.72), (.036, 1.76), (.030, 1.80), (0, 1.82)], WOODC, 14); m.lathe([(.046, .52), (.052, .52), (.052, .57), (.046, .57)], IRON, METAL, 14, solid=False)
    sweep(m, [(-.6, 1.95, 1.35), (-.57, 2.05, 1.35), (-.46, 2.095, 1.35), (-.34, 2.06, 1.35), (-.250, 1.99, 1.35), (-.255, 1.955, 1.35), (-.28, 1.940, 1.35), (-.305, 1.955, 1.35), (-.312, 1.980, 1.35)], [.017, .016, .015, .013, .011, .0085, .0080, .0075, .0065], IRON, seg=9); sweep(m, [(-.565, 1.80, 1.35), (-.50, 1.90, 1.35), (-.44, 2.085, 1.35)], .009, IRON, seg=7)
    with m.at((-.32, .256, -1.2)):                                # a locker, lid on iron hinges
        for y in range(2):
            for s in (-1, 1): pr.plank(m, (.56, .142, .022), WOODC, (0, .075 + y * .147, s * .189), rng, .005, .08, solid=False); pr.plank(m, (.022, .142, .356), WOODC, (s * .269, .075 + y * .147, 0), rng, .005, .08, solid=False)
        m.box((.56, .3, .4), WOODC, WOOD, pos=(0, .15, 0)); pr.drop(m)
        for i in range(3): pr.plank(m, (.62, .026, .150), WOODL, (0, .313, -.153 + i * .153), rng, .006, .1, solid=False)
        for x in (-.18, .18): m.box((.035, .006, .34), IRON, METAL, .002, pos=(x, .329, -.03), solid=False); [pr.nail(m, (x, .332, z_), 1, 1, .007) for z_ in (-.16, -.04, .10)]
        m.box((.075, .095, .010), BRASS, METAL, .003, pos=(0, .215, .204), fine=True, solid=False); m.box((.012, .03, .004), '#1c1a17', PLAIN, 0, pos=(0, .205, .211), solid=False); sweep(m, [(-.03, .255, .21), (-.028, .225, .222), (0, .212, .226), (.028, .225, .222), (.03, .255, .21)], .005, BRASS, seg=7)
    with m.at((.34, .256, -1.35)): pr.ropecoil(m, .22, 6, .019, rng)
    with m.at((.50, .256, .62)): pr.bucket(m, rng)
    m.box((.50, .035, .34), CREAM, CLOTH, .014, pos=(0, .488, -.348), fine=True, solid=False); [m.box((.505, .004, .016), RED, CLOTH, 0, pos=(0, .5065, -.468 + i * .24), solid=False) for i in (0, 1)]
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
def buoy(m):                   # riveted in two halves, with a rubbing band; scraped, and weedy below
    rng = np.random.default_rng(8); K = np.array([(0, -.52), (.10, -.515), (.27, -.45), (.41, -.30), (.485, -.12), (.50, .02), (.485, .15), (.42, .31), (.30, .46), (.185, .565), (.125, .635), (.108, .70), (.106, .80)]); prof = pr.curve([(r, y, 0) for r, y in K], 4)[:, :2]
    def coat(V):
        y = V[..., 1]; a = np.arctan2(V[..., 2], V[..., 0]); n = fbm(np.stack([np.cos(a) * 3, y * 6, np.sin(a) * 3], -1), 4); c = np.where(((y > -.10) & (y < .035) | (y > .115) & (y < .150))[..., None], rgb(CREAM), rgb(RED)); c = c * (.82 + .34 * noise(np.stack([a * 0 + np.cos(a) * 2, y * 2, np.sin(a) * 2], -1)))[..., None]
        chip = np.clip((n - .585) * 16, 0, 1); c = mix_(c, rgb('#5c3a28'), chip); run = np.clip(noise(np.stack([a * 9, y * .8, a * 0], -1)) - .66, 0, 1) * 2 * (y > -.3) * (y < .1); c = mix_(c, rgb('#7a4a2c'), run); green = np.clip((-.24 - y + (n - .5) * .5) * 5, 0, 1); return mix_(c, rgb('#3e4a2c'), green * .85)
    at = lambda v, k: np.interp(v * (len(prof) - 1), np.arange(len(prof)), prof[:, k]); rows = np.sort(np.r_[np.linspace(0, 1, 113), np.interp([-.101, -.099, .034, .036, .114, .116, .149, .151], prof[:, 1], np.linspace(0, 1, len(prof)))]); row = lambda v: rows[np.round(v * 120).astype(int)]          # a ring of points either side of each edge of the bands
    m.grid(lambda u, v: np.stack([at(row(v), 0) * np.cos(-u * 6.28318), at(row(v), 1), at(row(v), 0) * np.sin(-u * 6.28318)], -1), 110, 120, coat, METAL, solid=False)
    m.lathe([(0, -.52), (.3, -.42), (.48, -.1), (.5, .1), (.3, .45), (.1, .62), (.09, .8), (0, .82)], RED, METAL, 12); pr.drop(m)
    m.lathe([(.494, .050), (.522, .054), (.530, .066), (.530, .092), (.522, .104), (.490, .108)], IRON, METAL, 48, solid=False)
    for k in range(20): a = k * math.pi / 10; m.ball(.0125, IRON, METAL, (.531 * math.cos(a), .079, .531 * math.sin(a)), .9, 8, 5, solid=False)
    m.lathe([(.104, .775), (.150, .780), (.155, .790), (.155, .812), (.146, .820), (0, .822)], IRON, METAL, 24, solid=False)
    for k in range(6): a = k * math.pi / 3; m.lathe([(0, 0)] and [(.016, .820), (.016, .834), (0, .836)], IRON, METAL, 6, solid=False) if False else m.ball(.016, IRON, METAL, (.126 * math.cos(a), .824, .126 * math.sin(a)), .7, 6, 4, solid=False)
    sweep(m, pr.curve([(-.075, .81, 0), (-.085, .90, 0), (-.055, .985, 0), (0, 1.015, 0), (.055, .985, 0), (.085, .90, 0), (.075, .81, 0)], 5), .024, IRON, seg=10, solid=False); sweep(m, ring(.070, 25, 'yz' if False else 'xy', (0, .955, 0)), .001, IRON, seg=3, solid=False) if False else None
    for k in range(9):
        a, y, L = rng.uniform(0, 6.28), rng.uniform(-.46, -.34), rng.uniform(.10, .26); r = float(np.interp(y, prof[:, 1], prof[:, 0])); e = np.array([math.cos(a), 0, math.sin(a)]); m.tube([e * r + (0, y, 0), e * (r - .03) + (0, y - L * .5, 0), e * (r - .10) + (0, y - L, 0)], [.012, .009, .002], '#46552f', CLOTH, 5, solid=False)

@part
def lantern(m):     # a storm lantern, held by the bail; origin at the top of it
    y = -.30; TIN = '#79847f'; soot = lambda c, k: rgb(c) * k
    # the tank: rolled seams, a filler cap, a burner on top
    m.lathe([(0, y - .130), (.072, y - .130), (.078, y - .127), (.0835, y - .1275), (.0850, y - .124), (.0835, y - .1205), (.0815, y - .119), (.0815, y - .088), (.0835, y - .0865), (.0850, y - .083), (.0835, y - .0795), (.079, y - .078), (.060, y - .066), (.046, y - .062), (.040, y - .061)], GREEN, METAL, 44, solid=False)
    with m.at((.052, y - .073, .036), roll=-22, pitch=22): m.lathe([(.0125, -.006), (.0125, .004), (.0150, .005), (.0150, .013), (.0130, .0155), (0, .0160)], BRASS, METAL, 22, solid=False); [m.box((.0016, .008, .0016), BRASS, METAL, .0003, pos=(.0150 * math.cos(q), .009, .0150 * math.sin(q)), solid=False) for q in np.linspace(0, 6.28, 17)[:-1]]
    m.lathe([(.040, y - .062), (.040, y - .050), (.044, y - .048), (.044, y - .044), (.030, y - .040), (.022, y - .030), (.012, y - .026), (.0085, y - .024), (.0085, y - .021), (0, y - .021)], BRASS, METAL, 32, solid=False)
    for i in range(20): q = i * .31416; m.ball(.0022, '#3a2a14', PLAIN, (.0425 * math.cos(q), y - .056, .0425 * math.sin(q)), seg=5, rings=4, solid=False) if False else m.box((.003, .007, .003), '#2c2010', PLAIN, 0, pos=(.0390 * math.cos(q), y - .056, .0390 * math.sin(q)), solid=False)
    m.box((.013, .012, .0035), '#d9cfb4', CLOTH, .0008, pos=(0, y - .018, 0), solid=False)                                 # the wick
    with m.at((.044, y - .052, -.018), roll=-90): m.lathe([(.0022, -.006), (.0022, .034)], BRASS, METAL, 10, solid=False); m.lathe([(0, .033), (.0095, .033), (.0105, .0345), (.0105, .0375), (.0095, .039), (0, .039)], BRASS, METAL, 18, solid=False)       # and the wheel that turns it up
    # two tubes carry air from the hood down to the flame
    for s in (-1, 1):
        sweep(m, [(s * .058, y - .072, 0), (s * .082, y - .060, 0), (s * .101, y - .030, 0), (s * .104, y + .030, 0), (s * .101, y + .090, 0), (s * .084, y + .128, 0), (s * .050, y + .142, 0)], [.0105, .0100, .0095, .0095, .0095, .0100, .0105], GREEN, seg=16, solid=False)
        for q in (y - .036, y + .094): 
            with m.at((s * .1025, q, 0), roll=s * 4): m.lathe([(.0100, -.004), (.0116, -.003), (.0116, .003), (.0100, .004)], TIN, METAL, 18, solid=False)
        with m.at((s * .1095, y + .106, 0), roll=-90 * s): m.lathe([(0, 0), (.0070, 0), (.0070, .003), (.0035, .004), (.0035, .0075), (.0055, .0085), (0, .0100)], TIN, METAL, 14, solid=False)            # ears for the bail
    # hood and chimney, sooty round the top
    m.lathe([(.056, y + .118), (.060, y + .117), (.0625, y + .1185), (.0615, y + .122), (.052, y + .130), (.047, y + .138), (.047, y + .150), (.050, y + .152), (.050, y + .156), (.040, y + .160), (.040, y + .182)], GREEN, METAL, 40, solid=False)
    m.lathe([(.040, y + .182), (.058, y + .180), (.0605, y + .182), (.059, y + .186), (.042, y + .197), (.030, y + .201), (.014, y + .203), (0, y + .2035)], soot(GREEN, .62), METAL, 36, solid=False)
    for i in range(12): q = i * .5236; m.box((.006, .013, .003), '#15120e', PLAIN, 0, pos=(.0402 * math.cos(q), y + .171, .0402 * math.sin(q)), solid=False) if i % 3 == 0 else m.ball(.0035, '#15120e', PLAIN, (.0388 * math.cos(q), y + .171, .0388 * math.sin(q)), seg=8, rings=5, solid=False)
    m.lathe([(.054, y + .1185), (.050, y + .112), (.044, y + .112)], TIN, METAL, 32, solid=False); m.lathe([(.045, y - .046), (.054, y - .046), (.056, y - .042), (.054, y - .038), (.0515, y - .038), (.053, y - .042), (.045, y - .0435)], TIN, METAL, 32, solid=False)
    m.lathe([(0, y + .180), (.036, y + .179), (.0385, y + .160), (.0455, y + .151), (.0455, y + .138), (.0505, y + .129), (.0590, y + .1195)], '#1c1712', METAL, 32, flip=False, solid=False)          # its sooty inside, seen up through the glass
    # wires that keep the globe from knocks
    for h, R in ((y + .012, .0800), (y + .072, .0785)): sweep(m, [(R * math.cos(a_), h, R * math.sin(a_)) for a_ in np.linspace(.28, math.pi - .28, 25)] , .0017, TIN, seg=7, solid=False); sweep(m, [(R * math.cos(a_), h, -R * math.sin(a_)) for a_ in np.linspace(.28, math.pi - .28, 25)], .0017, TIN, seg=7, solid=False); [m.tube([(R * math.cos(q), h, R * math.sin(q)), (.097 * s_, h, .004 * np.sign(math.sin(q)))], .0017, TIN, METAL, 7, solid=False) for q, s_ in ((.28, 1), (-.28, 1), (math.pi - .28, -1), (math.pi + .28, -1))]
    for s in (-1, 1): sweep(m, [(0, y - .046, s * .050), (0, y - .010, s * .078), (0, y + .040, s * .0835), (0, y + .085, s * .075), (0, y + .118, s * .056)], .0017, TIN, seg=7, solid=False)
    # the bail, with a turned grip
    bow = pr.curve([(-.118, y + .106, 0), (-.123, y + .150, 0), (-.117, y + .215, 0), (-.090, -.038, 0), (-.060, -.010, 0), (-.040, 0, 0)], 6); sweep(m, np.concatenate([bow, bow[::-1] * (-1, 1, 1)]), .0024, TIN, seg=9, solid=False)
    for s in (-1, 1): sweep(m, [(s * .118 + .0062 * math.cos(q), y + .106 + .0062 * math.sin(q), 0) for q in np.linspace(0, 6.28, 17)], .0022, TIN, seg=7, solid=False)
    with m.at((-.036, 0, 0), roll=-90): pr.turned(m, [(.0040, 0), (.0078, .001), (.0088, .004), (.0080, .010), (.0092, .022), (.0098, .036), (.0092, .050), (.0080, .062), (.0088, .068), (.0078, .071), (.0040, .072)], '#8a4b2c', 18, solid=False)
@part
def lantern_glass(m):
    y = -.30; m.lathe([(.047, y - .043), (.058, y - .030), (.0690, y - .005), (.0735, y + .025), (.0715, y + .055), (.0620, y + .085), (.0520, y + .103), (.0480, y + .114)], '#fff3d6', GLASS, 40, solid=False, crease=180)
@part
def flame(m):
    j = len(m.P); m.lathe([(.004, -.313), (.0105, -.308), (.0140, -.299), (.0125, -.286), (.0070, -.268), (.0025, -.254), (0, -.248)], '#ffc067', GLOW, 18, solid=False, crease=180); m.warp(lambda p: p * (1, 1, .55), j)
    j = len(m.P); m.lathe([(.003, -.3135), (.0110, -.311), (.0118, -.306), (.0100, -.303)], '#5a86c8', GLOW, 14, solid=False); m.warp(lambda p: p * (1.05, 1, .60), j)


# ---- the revolver: origin where the palm closes, barrel along -z ----
Y = .078                       # bore height over the palm
STEELB, STEELW, WALNUT = '#39434b', '#5f6c74', '#7a3f22'       # blued, worn, and the grip
def screw(m, p, s, r=.0030, a=20, c=STEELW):                  # a slotted screw head facing +-x
    with m.at(p, roll=-90 * s): m.lathe([(r, -.0006), (r, .0004), (r * .8, .0010), (0, .0012)], c, METAL, 16, solid=False); m.box((r * 1.7, .0003, r * .32), '#0d0f11', PLAIN, 0, pos=(0, .00122, 0), solid=False) if a == 0 else None
    if a:
        with m.at(p, roll=-90 * s):
            with m.at(yaw=a): m.box((r * 1.7, .0003, r * .32), '#0d0f11', PLAIN, 0, pos=(0, .00122, 0), solid=False)
def scroll(m, pts, s, c=BRASS, r=.00035): sweep(m, [(s * x, y, z) for x, y, z in pts], r, c, seg=5, solid=False)      # a line let into the metal

@part
def gun_frame(m):
    # the frame: strap under the cylinder, shield behind it, and the tang the grip is built on
    O = rounded([(-.1165, .0340), (-.1130, .0420), (-.1060, .0436), (-.0985, .0470), (-.0900, .0500, 1), (-.0145, .0500, 1), (-.0145, .0960, 1), (-.0060, .0995), (.0010, .0960), (.0065, .0880), (.0125, .0760, 1), (.0190, .0740), (.0290, .0690), (.0335, .0600), (.0320, .0500), (.0285, .0420), (.0100, .0300), (-.0080, .0240), (-.0300, .0262), (-.0700, .0262), (-.0960, .0258), (-.1100, .0252)], 7)
    cut(m, O, .0215, .0022, STEELB)
    with m.at((0, Y, -.0145), pitch=-90): m.lathe([(0, -.0002), (.0262, -.0002), (.0275, -.0014), (.0275, -.0050), (.0262, -.0078), (.0215, -.0125), (.0130, -.0165), (0, -.0180)], STEELB, METAL, 48, solid=False); m.lathe([(.0232, .0000), (.0236, .0004), (.0240, .0000)], STEELW, METAL, 40, solid=False)
    for s in (-1, 1):                                         # side plate, its screws, a line of brass round it
        cut(m, rounded([(-.0800, .0455), (-.0300, .0460), (-.0150, .0440), (-.0060, .0520), (.0080, .0620), (.0200, .0620), (.0270, .0560), (.0230, .0460), (.0080, .0345), (-.0100, .0290), (-.0400, .0295), (-.0780, .0300)], 5), .0010, .0004, '#434e57', x=s * .0109)
        scroll(m, [(.01155, q[1], q[0]) for q in (lambda K: np.r_[K, K[:1]])(rounded([(-.0770, .0437), (-.0310, .0440), (-.0130, .0420), (-.0050, .0495), (.0090, .0600), (.0190, .0600), (.0250, .0550), (.0212, .0470), (.0070, .0362), (-.0105, .0308), (-.0400, .0313), (-.0755, .0318)], 4))], s)
        for t in range(3): c = np.array([-.066 + t * .0155, .0378]); a = np.linspace(0, 9.4, 26); scroll(m, [(.01165, c[1] + .0045 * (1 - q / 12) * math.sin(q) * (1 if t % 2 else -1), c[0] + .0052 * (1 - q / 12) * math.cos(q)) for q in a], s, BRASS, .00030)
        for y, z, r, a in ((.0378, -.0165, .0034, 25), (.0560, .0195, .0034, -50), (.0580, -.0020, .0026, 70)): screw(m, (s * .0113, y, z), s, r, a)
        screw(m, (s * .0106, .034, -.108), s, .0062, 40, BRASS)
    # grip: a steel strap front and back, chequered walnut between
    C = np.array([(.0580, .0230), (.0420, .0185), (.0220, .0145), (.0000, .0148), (-.0220, .0195), (-.0440, .0275), (-.0660, .0365), (-.0840, .0432)]); W = np.array([.0100, .0118, .0128, .0132, .0138, .0146, .0156, .0162]); Dp = np.array([.0120, .0160, .0170, .0178, .0190, .0200, .0216, .0225])
    from scipy.interpolate import CubicSpline; tt = np.linspace(0, 1, len(C)); cy, cz, cw, cd = (CubicSpline(tt, q) for q in (C[:, 0], C[:, 1], W, Dp))
    def skin(a, t, o=0.0):                                    # a: 0 the +x side, 90 the back
        ny, nz = cy(t, 1), cz(t, 1); L = np.hypot(ny, nz); dy, dz = nz / L, -ny / L; e = lambda v, p: np.sign(v) * np.abs(v) ** p; x = e(np.cos(a), .86) * (cw(t) + o); d = e(np.sin(a), .92) * (cd(t) + o); return np.stack([x, cy(t) + dy * d * 1, cz(t) + dz * d], -1)
    R = math.radians
    m.grid(lambda u, v: skin(u * 6.28318, v, -.0008), 56, 34, STEELB, METAL, solid=False); pr.point_out(m, (0, -.01, .02))
    for s in (0, 1):
        a0, a1, t0, t1 = R(-62 + 180 * s), R(62 + 180 * s), .20, .985
        def edge(u, v): a = a0 + (a1 - a0) * u; t = t0 + (t1 - t0) * v; h = np.minimum(np.minimum(u, 1 - u) * 26, np.minimum(v, 1 - v) * 40); return skin(a, t, .0018 * np.sqrt(np.clip(1 - (1 - np.clip(h, 0, 1)) ** 2, 0, 1)) - .0006)
        m.grid(edge, 40, 44, WALNUT, WOOD, solid=False); pr.point_out(m, (0, -.02, .022))
        nu, nv = 13, 26; T_, N_, C_ = [], [], []                                             # the chequering: little pyramids in diamonds
        for i in range(nu * 2):
            for j in range(nv * 2):
                if (i + j) % 2: continue
                u, v = (i + .5) / (2 * nu), (j + .5) / (2 * nv); 
                if abs(u - .5) > .34 or not .20 < v < .87 or (u - .5) ** 2 / .115 + (v - .535) ** 2 / .1125 > 1: continue
                q = lambda du, dv, o: skin(np.float64(a0 + (a1 - a0) * (u + du / (2 * nu))), np.float64(t0 + (t1 - t0) * (v + dv / (2 * nv))), o); K = [q(1, 0, .00112), q(0, 1, .00112), q(-1, 0, .00112), q(0, -1, .00112)]; top = q(0, 0, .00205); mid = np.mean(K, 0)
                for k in range(4): f = np.cross(K[k] - top, K[(k + 1) % 4] - top); f *= np.sign(f @ (top - mid)); T_.append([top, K[k], K[(k + 1) % 4]]); N_.append([f / np.linalg.norm(f)] * 3); C_.append([rgb(WALNUT) * 1.35, rgb(WALNUT) * .55, rgb(WALNUT) * .55])
        m.tris(T_, N_, np.array(C_), CLOTH, solid=False)
        g = np.linspace(0, 2 * np.pi, 49); u = .5 + .355 * np.cos(g); v = .535 + .345 * np.sin(g); m.tube(skin(a0 + (a1 - a0) * u, t0 + (t1 - t0) * v, .0011), .00055, '#4a2412', WOOD, 5, solid=False)
        o = skin(np.float64((a0 + a1) / 2), np.float64(t0 + (t1 - t0) * .105), .0012); sg = 1 if s == 0 else -1
        with m.at(tuple(o), roll=-90 * sg): m.lathe([(.0058, -.001), (.0058, .0004), (.0050, .0010), (.0044, .0006), (0, .0006)], BRASS, METAL, 24, solid=False); [m.box((.0008, .0006, .0066), BRASS, METAL, .0002, pos=(0, .0009, 0), solid=False) if False else None]
        for k in range(3):                                    # a heron's three toes, on the medal
            with m.at(tuple(o), roll=-90 * sg): m.tube([(0, .0010, .0006), (.0034 * math.sin((k - 1) * .75), .0010, -.0034 * math.cos((k - 1) * .75))], .00045, '#6b4a16', METAL, 5, solid=False)
        screw(m, tuple(skin(np.float64((a0 + a1) / 2), np.float64(t0 + (t1 - t0) * .93), .0012)), sg, .0026, 35, BRASS)
    e = skin(np.linspace(0, 2 * np.pi, 41), np.full(41, 1.0), .0012); c = e.mean(0); ax = np.array([0, float(cy(1, 1)), float(cz(1, 1))]); ax /= np.linalg.norm(ax)                 # butt cap
    def butt(u, v): i = u * 40; P = np.stack([np.interp(i, np.arange(41), e[:, k]) for k in range(3)], -1); k = np.interp(v, [0, .35, .6, .85, 1], [1, 1.03, .98, .62, 0])[..., None]; return c + (P - c) * k + ax * np.interp(v, [0, .35, .6, .85, 1], [-.003, .0022, .0050, .0072, .0076])[..., None]
    m.grid(butt, 40, 12, BRASS, METAL, solid=False); pr.point_out(m, tuple(c - ax * .004))
    b = c + ax * .0070; m.ball(.0034, BRASS, METAL, tuple(b), seg=12, rings=8, solid=False); sweep(m, [tuple(b + ax * .0095 + np.array([.0085 * math.cos(q), 0, 0]) + ax * .0085 * math.sin(q)) for q in np.linspace(0, 6.2832, 25)], .0012, BRASS, seg=8, solid=False)
    g = np.array([(0, .0262, -.0100), (0, .0120, -.0098), (0, .0010, -.0135), (0, -.0060, -.0220), (0, -.0090, -.0340), (0, -.0070, -.0470), (0, .0000, -.0570), (0, .0110, -.0625), (0, .0268, -.0680)]); g = np.stack([CubicSpline(np.arange(9), g[:, k])(np.linspace(0, 8, 45)) for k in range(3)], 1); ribbon(m, g, np.interp(np.linspace(0, 1, 45), [0, .5, 1], [.0060, .0092, .0070]), .0028, BRASS)
@part
def gun_barrel(m):             # turns about the hinge: origin at the hinge pin
    o = Y - .034; b = o + .0155; ZR = .0375                   # the cylinder's axle, the bore that its top chamber comes round to, and the breech end
    a = np.radians(np.arange(8) * 45 + 22.5); F = lambda r, z: np.stack([r / math.cos(R8) * np.cos(a), b + r / math.cos(R8) * np.sin(a), np.full(8, z)], 1); R8 = math.radians(22.5); T_, N_ = [], []
    rings_ = [(.0122, -.1160), (.0127, -.1152), (.0127, -.1090), (.0118, -.1080), (.0135, .0060), (.0135, .0062)]
    for (r0, z0), (r1, z1) in zip(rings_, rings_[1:]):
        A, B = F(r0, z0), F(r1, z1)
        for k in range(8):
            j = (k + 1) % 8; n_ = np.array([math.cos(math.radians(k * 45 + 45)), math.sin(math.radians(k * 45 + 45)), 0]); n_ = n_ + np.array([0, 0, -(r1 - r0) / max(z1 - z0, 1e-4)]) if z1 - z0 < .002 else n_; n_ = n_ / np.linalg.norm(n_); T_ += [[A[k], A[j], B[j]], [A[k], B[j], B[k]]]; N_ += [[n_] * 3] * 2
    m.tris(T_, N_, STEELB, METAL, solid=False)
    with m.at((0, o, .0100), pitch=90): m.lathe([(.0070, 0), (.0070, .0265), (.0058, .0290), (0, .0290)], STEELB, METAL, 24, solid=False)          # what the cylinder turns on
    with m.at((0, b, 0), pitch=-90):
        m.lathe([(.0060, .070), (.0060, .1155), (.0066, .1166), (.0090, .1172), (.0121, .1163), (.0124, .1150)], STEELW, METAL, 32, solid=False); m.lathe([(0, .080), (.0061, .080)], '#050607', PLAIN, 24, solid=False)      # crown and bore
        m.lathe([(.0146, .001), (.0158, -.001), (.0158, -.004), (.0148, -.006), (.0148, -.0300), (.0130, -.0330), (.0105, -.0335), (.0105, -.0368), (.0065, -ZR), (0, -ZR)], STEELB, METAL, 40, solid=False)
        for q in (.0095, .0125): m.lathe([(.0135, q - .0006), (.0148, q - .0004), (.0148, q + .0004), (.0135, q + .0006)], BRASS, METAL, 8, solid=False) if False else None
    for z in (-.0050, -.0085, -.1050): P = F(.0131 if z > -.05 else .0121, z); m.tube(np.concatenate([P, P[:1]]), .00045, BRASS, METAL, 5, solid=False)           # brass let into the flats
    # rib, strap over the cylinder, latch
    cut(m, rounded([(-.1150, b + .0105, 1), (-.1150, b + .0152), (-.1100, b + .0166), (-.0400, b + .0174), (.0100, b + .0180), (.0220, o + .0338), (.0330, o + .0342), (.0600, o + .0345), (.0920, o + .0338), (.1045, o + .0310), (.1062, o + .0240), (.1010, o + .0225, 1), (.0990, o + .0282, 1), (.0370, o + .0278, 1), (.0300, o + .0215, 1), (.0100, b + .0080, 1)], 6), .0090, .0014, STEELB)
    for i in range(16): m.box((.0066, .0006, .0012), '#20272c', METAL, 0, pos=(0, o + .0345 + .0001 * 0, .040 + i * .0030), solid=False)        # cut across to stop it shining in your eye
    cut(m, rounded([(-.1110, b + .0155, 1), (-.1080, o + .0362), (-.1015, o + .0388), (-.0960, o + .0368), (-.0890, b + .0160, 1)], 6), .0026, .0005, STEELB); m.ball(.0021, '#f0c75a', METAL, (0, o + .0385, -.1008), seg=12, rings=8, solid=False)
    for s in (-1, 1): cut(m, rounded([(.0880, o + .0325, 1), (.0890, o + .0392), (.0920, o + .0402), (.0960, o + .0392), (.0985, o + .0318, 1)], 4), .0028, .0005, STEELB, x=s * .0030); m.lathe([(0, 0)], IRON) if False else None
    with m.at((0, o + .0285, .1030), roll=90): m.lathe([(0, -.0085), (.0036, -.0085), (.0044, -.0075), (.0044, -.0055), (.0030, -.0050), (.0030, .0050), (.0044, .0055), (.0044, .0075), (.0036, .0085), (0, .0085)], BRASS, METAL, 20, solid=False)
    # the lump that ties barrel to hinge, and the ejector's housing under the barrel
    cut(m, rounded([(.0086, -.0005), (.0050, .0072), (.0100, .0110, 1), (.0290, .0180, 1), (.0290, b - .0095, 1), (-.0200, b - .0080, 1), (-.0290, b - .0110), (-.0235, b - .0230), (-.0125, .0100), (-.0070, -.0055), (.0020, -.0088)], 6), .0150, .0022, STEELB)
    with m.at((0, b - .0188, 0), pitch=-90): m.lathe([(.0052, .010), (.0056, .012), (.0056, .080), (.0062, .082), (.0062, .086), (.0045, .0885), (0, .0890)], STEELB, METAL, 24, solid=False); m.lathe([(.0028, .088), (.0028, .094), (.0044, .095), (.0044, .099), (0, .1005)], BRASS, METAL, 18, solid=False)
    cut(m, rounded([(-.0960, b - .0100, 1), (-.0920, b - .0160), (-.0840, b - .0205, 1), (-.0150, b - .0205, 1), (-.0150, b - .0100, 1)], 5), .0048, .0008, STEELB)
    for s in (-1, 1): screw(m, (s * .0074, .0130, -.0060), s, .0026, 15); scroll(m, [(.0077, b - .0140 - .0010 * i, -.0170 + .0040 * i) for i in range(6)], s)
@part
def gun_cylinder(m):           # axis along z, origin at its middle
    L, R0 = .0260, .0257
    def f(u, v):
        a = u * 6.28318; z = np.interp(v, [0, .035, .07, .93, .965, 1], [-L, -L + .0004, -L + .0018, L - .0018, L - .0004, L]); r = np.interp(v, [0, .035, .07, .93, .965, 1], [R0 - .0018, R0 - .0005, R0, R0, R0 - .0005, R0 - .0018]); w = (a * 3 / np.pi + 1) % 2 - 1; g = w * np.pi / 3 * R0; e = np.clip((z - .0040) / .0062, 0, 1); hw = .0056 * np.sqrt(np.clip(1 - e * e, 0, 1)); k = np.clip(1 - (g / np.maximum(hw, 1e-6)) ** 2, 0, 1); return np.stack([np.cos(a) * (r - .0036 * np.sqrt(k) * (hw > 1e-5) * (hw / .0056)), np.sin(a) * (r - .0036 * np.sqrt(k) * (hw > 1e-5) * (hw / .0056)), z], -1)
    m.grid(f, 180, 46, lambda V: np.where((np.hypot(V[..., 0], V[..., 1]) < R0 - .0006)[..., None], rgb(STEELW) * .80, rgb(STEELW)), METAL, solid=False); pr.point_out(m, (0, 0, 0))
    for s in (-1, 1):
        with m.at((0, 0, s * L), pitch=90 * s): m.lathe([(R0 - .0018, 0), (.0082, 0), (.0078, .0005), (.0060, .0005), (.0040, .0012), (0, .0014)], STEELB, METAL, 48, solid=False)
        for i in range(6):
            q = math.radians(i * 60 + 30); c = (.0155 * math.cos(q), .0155 * math.sin(q))
            with m.at((*c, s * (L + .0001)), pitch=90 * s): m.lathe([(.0066, .0000), (.0063, .0004), (.0059, .0000)], STEELW, METAL, 22, solid=False); m.lathe([(.0059, .0001), (0, .0001)], '#07080a', PLAIN, 22, solid=False)
    for i in range(6): q = math.radians(i * 60 + 30 + 9); m.box((.0030, .0012, .0056), '#1a2025', METAL, .0004, pos=(R0 * math.cos(q), R0 * math.sin(q), .0170), solid=False) if False else m.ball(.0019, '#161b1f', PLAIN, ((R0 - .0008) * math.cos(q), (R0 - .0008) * math.sin(q), .0180), seg=8, rings=5, solid=False)
    a = np.linspace(0, 6.28318, 61); m.tube(np.stack([np.cos(a) * (R0 + .0001), np.sin(a) * (R0 + .0001), a * 0 + .0225], 1), .00035, BRASS, METAL, 5, solid=False)
@part
def gun_hammer(m):
    cut(m, rounded([(-.0040, -.0050), (.0045, -.0050), (.0070, .0060), (.0085, .0180), (.0150, .0245), (.0230, .0262), (.0250, .0290), (.0200, .0318), (.0100, .0320), (.0030, .0300), (-.0030, .0330), (-.0090, .0325, 1), (-.0092, .0255, 1), (-.0030, .0180), (-.0055, .0060)], 6), .0072, .0010, STEELW)
    for i in range(6): m.box((.0098, .0007, .0009), '#2a3238', METAL, .0002, pos=(0, .0319 - .0007 * i * .6, .0105 + i * .0021), solid=False)
    cut(m, rounded([(.0080, .0290), (.0160, .0300), (.0240, .0275), (.0255, .0292), (.0200, .0318), (.0100, .0321)], 4), .0110, .0010, STEELW)
@part
def gun_trigger(m): t = np.linspace(0, 1, 16); ribbon(m, np.stack([t * 0, .004 - .031 * t, -.0010 - .0085 * np.sin(t * 2.2) + .0080 * t * t], 1), np.interp(t, [0, .6, 1], [.0062, .0074, .0050]), np.interp(t, [0, 1], [.0060, .0026]), BRASS)
@part
def cartridge(m):              # nose along -z
    with m.at(pitch=-90):
        m.lathe([(0, -.0180), (.0066, -.0180), (.0072, -.0176), (.0072, -.0160), (.0064, -.0155), (.0056, -.0148), (.0058, -.0140), (.0058, .0040), (.0056, .0046), (.0058, .0052), (.0057, .0062)], BRASS, METAL, 20); m.lathe([(.0056, .006), (.0056, .009), (.0050, .013), (.0036, .0170), (.0018, .0188), (0, .0192)], '#77706a', METAL, 18)
        m.lathe([(0, -.01815), (.0024, -.01815), (.0027, -.0180)], '#b87a4a', METAL, 14)
@part
def casing(m):
    with m.at(pitch=-90): m.lathe([(0, -.0180), (.0066, -.0180), (.0072, -.0176), (.0072, -.0160), (.0064, -.0155), (.0056, -.0148), (.0058, -.0140), (.0058, .0078), (.0050, .0080), (.0049, -.012), (0, -.012)], BRASS, METAL, 18); m.lathe([(0, -.01805), (.0024, -.01815), (.0027, -.0180)], '#5d4630', METAL, 14); m.lathe([(.0049, .0070), (.0047, -.0118), (0, -.0118)], '#2a2119', PLAIN, 14, flip=True)
@part
def cartridge_box(m):          # a leather pouch on the belt, or the same thing left lying: rounds standing in a wooden block
    f = lambda p: smax(slab(p, (0, .024, 0), (.066, .030, .046), .012), p[:, 1] - .046, .004) + (fbm(p * 24, 2) - .5) * .0016
    sculpt(m, f, (-.08, -.02, -.06), (.08, .06, .06), .0028, lambda p, n: rgb('#7d4a2a') * (.92 + .16 * fbm(p * 30, 2))[:, None], CLOTH)
    m.box((.116, .010, .076), WOODC, WOOD, .002, pos=(0, .0455, 0)); e = lambda x, y, z: [(x * a_, y, z * b_) for a_, b_ in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))]
    for y, c in ((.0400, '#5c351d'),): P = np.array(rounded([(-.0655, -.0455, 1), (-.0580, -.0480), (.0580, -.0480), (.0670, -.0400), (.0670, .0400), (.0580, .0480), (-.0580, .0480), (-.0670, .0400), (-.0670, -.0400)], 4)); P = np.stack([P[:, 0], P[:, 0] * 0 + y, P[:, 1]], 1); m.tube(P[2:], .0022, c, CLOTH, 7); stitches(m, P[2:] * (1.0, 1, 1.0) - [0, .0050, 0], every=.0052, r=.0006)
    for i in range(5):
        for j in range(3):
            with m.at((-.046 + i * .023, .0507, -.025 + j * .025)): m.lathe([(.0070, 0), (0, .0002)], '#1d140c', PLAIN, 14)          # fifteen holes; the game stands a round in as many as you have
    for x in (-.036, .036): ribbon(m, [(x, y, -.0480 - .0012 * math.sin((y - .004) * 90)) for y in np.linspace(.002, .042, 8)], .015, .0028, '#5c351d', CLOTH); m.ball(.0034, BRASS, METAL, (x, .012, -.0505), .6, 12, 7)
@part
def cartridge_head(m): m.lathe([(.0058, 0), (.0058, .0052), (.0064, .0058), (.0072, .0064), (.0072, .0080), (.0066, .0084), (.0027, .0084), (.0024, .0080), (0, .0080)], BRASS, METAL, 18)
@part
def holster(m):                # worn on the right hip; origin at the mouth, gun muzzle down, cut away behind so the trigger guard stands clear
    top = lambda z: .008 + .25 * np.clip(-z, 0, .04) - .080 * (lambda k: k * k * (3 - 2 * k))(np.clip((z - .010) / .030, 0, 1))
    def f(p):
        t = np.clip((p[:, 1] + .20) / .21, 0, 1); q = p * (1, 1, 1); rx, rz = .0155 + .0145 * t, .0315 + .0255 * t ** .35; d = (np.sqrt((q[:, 0] / rx) ** 2 + ((q[:, 2] + .004 * t) / rz) ** 2) - 1) * rx * .85; d = smax(d, np.maximum((p[:, 1] - top(p[:, 2])) * .5, -.196 - p[:, 1]), .006)
        return np.maximum(d, -np.maximum((np.sqrt((q[:, 0] / (rx - .0058)) ** 2 + ((q[:, 2] + .004 * t) / (rz - .0062)) ** 2) - 1) * rx * .85, -.186 - p[:, 1])) + (fbm(p * 34, 2) - .5) * .0022
    sculpt(m, f, (-.05, -.21, -.07), (.05, .035, .07), .0027, lambda p, n: rgb('#7a4526') * (.72 + .5 * fbm(p * (60, 45, 60), 2) + .16 * np.clip((p[:, 1] + .02) * 14, 0, 1))[:, None], CLOTH)
    N = lambda q: (lambda g: g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-6))(slope(f, q))
    for s in (-1, 1): P = np.stack([np.full(28, s * .035), np.linspace(-.182, -.066, 28), np.linspace(.0145, .0262, 28)], 1); P = np.stack([onto(f, p_[None], 14)[0] for p_ in P]); stitches(m, P, every=.0052, r=.0007, lift=N)
    a = np.linspace(0, 6.28318, 97); ta = lambda y: np.clip((y + .20) / .21, 0, 1); bz = lambda y: np.sin(a) * (.0315 + .0255 * ta(y) ** .35 - .0031) - .004 * ta(y); lo_, hi_ = a * 0 - .10, a * 0 + .03
    for _ in range(24): y = (lo_ + hi_) / 2; up = y > top(bz(y)); lo_, hi_ = np.where(up, lo_, y), np.where(up, y, hi_)
    rim = np.stack([np.cos(a) * (.0155 + .0145 * ta(y) - .0029), y - .0010, bz(y)], 1); m.tube(rim, .0036, '#54301a', CLOTH, 8)
    y = np.linspace(-.17, -.074, 20); m.tube(onto(f, np.stack([y * 0, y, np.interp(y, [-.17, -.01], [.034, .058])], 1), 12), .0024, '#54301a', CLOTH, 8)               # the welt down the back
    a = np.linspace(0, 6.28318, 41); band = onto(f, np.stack([.04 * np.cos(a), a * 0 - .082, .055 * np.sin(a)], 1), 14); ribbon(m, band + N(band) * .0012, .0150, .0026, '#5c351d', CLOTH, (0, 1, 0)); q = band[20]; m.box((.0035, .020, .017), BRASS, METAL, .0012, pos=tuple(band[0] + [.0022, 0, 0])); m.box((.0042, .012, .009), '#5c351d', CLOTH, .001, pos=tuple(band[0] + [.0024, 0, 0]))
    ribbon(m, [(-.0285, .072, 0), (-.0335, .060, 0), (-.0345, .030, 0), (-.0320, .000, 0), (-.0290, -.030, 0), (-.0265, -.050, 0)], .062, .0042, '#69391f', CLOTH, (0, 0, 1)); [m.ball(.0040, BRASS, METAL, (-.0318 + .001 * i, .010 - .045 * i, z), .7, 12, 7) for i in (0, 1) for z in (-.020, .020)]


# ---- gloves (right hand; the left is mirrored). Fingers point along -z, palm faces -x ----
GLOVE, CUFF = '#d6a24c', '#7a4526'
@part
def glove(m): sculpted.build(m)      # one skin, bent by game/hand.gd

@part
def arm(m): sculpted.arm(m)
@part
def belt(m):                   # hangs round where your hips would be
    a = np.linspace(0, 2 * np.pi, 97); R = lambda o: np.stack([(.185 + o) * np.cos(a), .0014 * np.sin(a * 6), (.135 + o) * np.sin(a)], 1); LC = '#6a3f22'
    ribbon(m, R(0), .046, .0042, LC, CLOTH, (0, 1, 0))
    for y in (-.0185, .0185): stitches(m, R(.0022) + [0, y, 0], every=.0058, r=.0007)
    # loops along the front left with rounds in them
    for i in range(7):
        q = math.radians(-128 - i * 8.2); c = np.array([.1895 * math.cos(q), 0, .1395 * math.sin(q)]); n = np.array([math.cos(q) / .185, 0, math.sin(q) / .135]); n /= np.linalg.norm(n); t = np.array([-n[2], 0, n[0]]); e = np.linspace(0, np.pi, 9)
        ribbon(m, [tuple(c + n * (.0088 * math.sin(k) - .001) - t * .0088 * math.cos(k)) for k in e], .0165, .0017, '#4f2c17', CLOTH, (0, 1, 0))
        if i in (2, 5): continue
        with m.at(tuple(c + n * .0042)): m.lathe([(0, .0215), (.0066, .0215), (.0072, .0210), (.0072, .0196), (.0058, .0186), (.0058, -.0060), (.0054, -.0130), (.0032, -.0190), (0, -.0205)][::-1], BRASS, METAL, 16)
    # a brass hook to hang the lantern by, riveted through
    q = math.acos(-.090 / .185); c = np.array([-.090, 0, -.135 * math.sin(q)]); ribbon(m, [tuple(c + [0, y_, -.0026]) for y_ in (.020, .008, -.004, -.016)], .013, .0018, BRASS, METAL, (1, 0, 0)); [m.ball(.0024, BRASS, METAL, tuple(c + [0, y_, -.0040]), .6, 10, 6) for y_ in (.015, .007)]
    sweep(m, [tuple(c + [0, y_, z_]) for y_, z_ in ((-.010, -.0030), (-.0150, -.0060), (-.0165, -.0140), (-.0135, -.0230), (-.0040, -.0275), (.0040, -.0285))], [.0030, .0030, .0030, .0028, .0025, .0022], BRASS, seg=9)
    # the buckle, in front
    q = math.radians(-90); z = -.1395
    P = np.array(rounded([(-.030, -.029), (.030, -.029), (.034, -.022), (.034, .022), (.030, .029), (-.030, .029), (-.034, .022), (-.034, -.022)], 4)); P = np.concatenate([P, P[:1]]); m.tube(np.stack([P[:, 0], P[:, 1], np.full(len(P), z - .0030)], 1), .0034, BRASS, METAL, 10)
    m.tube([(.0335, 0, z - .004), (.010, 0, z - .0072), (-.0335, 0, z - .0055)], [.0026, .0026, .0022], BRASS, METAL, 10)
    ribbon(m, [(-.030, 0, z - .0012), (.0, 0, z - .0030), (.040, 0, z - .0010), (.075, 0, -.1290), (.095, -.002, -.1215)], [.042, .042, .042, .040, .026], .0036, '#744628', CLOTH, (0, 1, 0)); [m.ball(.0022, '#1d110a', PLAIN, (x, 0, z - .0042 + max(0, x - .03) * .17), .5, 8, 5) for x in (.050, .064)]
    ribbon(m, [(.046, y_, z - .0062 + .0045 * (abs(y_) / .026) ** 6) for y_ in np.linspace(-.026, .026, 9)], .012, .0024, '#54301a', CLOTH, (1, 0, 0))
@part
def satchel(m):                # on the left hip; origin at the middle of its open mouth
    LC = '#8a5a34'
    def f(p):
        t = np.clip(-p[:, 1] / .25, 0, 1); d = slab(p, (0, -.078, 0), (.050, .180, .150), .034); d = d - .010 * np.sin(np.pi * t) * np.exp(-(p[:, 2] / .11) ** 2) * (np.abs(p[:, 0]) > .02); d = np.maximum(d, p[:, 1] - .002 + .012 * np.cos(p[:, 2] * 18) * 0)
        inner = slab(p, (0, -.050, 0), (.0452, .180, .1452), .030); return np.maximum(d, -np.maximum(inner, -.12 - p[:, 1])) + (fbm(p * 22, 2) - .5) * .0045
    sculpt(m, f, (-.075, -.275, -.165), (.075, .012, .165), .0044, lambda p, n: rgb(LC) * (.72 + .5 * fbm(p * 30, 2))[:, None] * np.where((np.abs(p[:, 0]) < .044) & (np.abs(p[:, 2]) < .144) & (p[:, 1] > -.125), .42, 1)[:, None], CLOTH)
    N = lambda q: (lambda g: g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-6))(slope(f, q))
    lip = np.array(rounded([(-.0480, -.118), (-.0400, -.1420), (.0400, -.1420), (.0480, -.118), (.0480, .118), (.0400, .1420), (-.0400, .1420), (-.0480, .118)], 6)); lip = np.concatenate([lip, lip[:1]]); m.tube(np.stack([lip[:, 0], np.full(len(lip), .0005), lip[:, 1]], 1), .0040, '#5c351d', CLOTH, 8)
    for s in (-1, 1):                                         # gusset seams, piped
        P = np.array([(s * .046, y, z) for y, z in rounded([(-.010, -.140, 1), (-.200, -.142), (-.246, -.105), (-.252, 0), (-.246, .105), (-.200, .142), (-.010, .140, 1)], 8)[:-8]]); P = onto(f, P, 8); m.tube(P, .0026, '#5c351d', CLOTH, 7); stitches(m, onto(f, P * (1, .955, .945), 8), every=.0072, r=.0009, lift=N)
    # the flap, thrown back over the outside, its two straps loose
    u_ = lambda u, v: np.stack([-.052 - .020 * np.sin(np.clip(v * 3.2, 0, 1.57)) - .006 * np.sin(v * 3.1), .012 * np.sin(np.clip(v * 9, 0, 3.14)) - .165 * v, (u - .5) * .27 * (1 - .10 * v ** 3)], -1); off = lambda u, v: u_(u, v) - np.stack([v * 0 + .0045, v * 0, v * 0], -1)
    m.grid(u_, 20, 16, '#5a381f', CLOTH, True); m.grid(off, 20, 16, lambda V: rgb('#7c4d2b') * (.75 + .45 * fbm(V.reshape(-1, 3) * 34, 2)).reshape(*V.shape[:-1], 1), CLOTH, True); t = np.linspace(0, 1, 40); E_ = np.concatenate([off(t * 0, t), off(t, t * 0 + 1)[1:], off(t * 0 + 1, t[::-1])[1:]]); m.tube(E_ + [.0022, 0, 0], .0032, '#5c351d', CLOTH, 7); stitches(m, np.concatenate([off(t * 0 + .035, t * .95), off(.035 + t * .93, t * 0 + .95)[1:], off(t * 0 + .965, t[::-1] * .95)[1:]]) - [.0010, 0, 0], every=.0072, r=.0009)
    for z in (-.07, .07):
        u0 = .5 + z / .27; t = np.linspace(.18, 1.0, 14); P = off(t * 0 + u0, t) - [.0022, 0, 0]; P = np.concatenate([P, P[-1] + np.array([(-.001, -.012, .001), (.003, -.026, .003), (.008, -.040, .004)])]); ribbon(m, P, .020, .0030, CUFF, CLOTH, (0, 0, 1)); c = P[7] - [.0030, 0, 0]
        q = np.array([(0, y, w) for y, w in ((-.013, -.0135), (.013, -.0135), (.013, .0135), (-.013, .0135), (-.013, -.0135))]); q = np.concatenate([np.linspace(q[i], q[i + 1], 6)[:-1] for i in range(4)] + [q[:1]]); m.tube(q + c, .0020, BRASS, METAL, 9); m.tube([tuple(c + [0, .013, 0]), tuple(c + [-.0015, -.013, 0])], .0016, BRASS, METAL, 8)
    ribbon(m, [(.045, -.05, 0), (.056, -.02, 0), (.058, .012, 0), (.050, .036, 0), (.040, .044, 0)], .040, .0045, '#69391f', CLOTH, (0, 0, 1))


# ---- what people asked for ----
@part
def tin(m):                    # recipe tin, held round the middle
    red, C = '#c9482f', lambda w, d, rr: np.array(rounded([(-d + rr, -w, 1), (d - rr, -w), (d - rr * .3, -w + rr * .3), (d, -w + rr), (d, w - rr), (d - rr * .3, w - rr * .3), (d - rr, w), (-d + rr, w), (-d + rr * .3, w - rr * .3), (-d, w - rr), (-d, -w + rr), (-d + rr * .3, -w + rr * .3)], 3)); flat = lambda o, t, b, c, y: None
    def slab_(o, t, b, c, y):
        with m.at((0, y, 0), roll=90): cut(m, o, t, b, c, METAL)
    O = C(.085, .0575, .014)[:, [1, 0]]; slab_(O[:, ::-1] if False else np.stack([O[:, 1], O[:, 0]], 1), .072, .0022, red, -.0055)
    L = C(.0875, .0600, .016); slab_(L, .024, .0050, CREAM, .0400); e = np.concatenate([L, L[:1]]); up = lambda y, k=1.0: np.stack([e[:, 1] * k, np.full(len(e), y), e[:, 0] * k], 1); m.tube(up(.0290, 1.004), .0017, CREAM, METAL, 8); m.tube(up(-.0412, .968), .0015, red, METAL, 8)
    m.tube(up(.0400, 1.0005), .0008, RED, METAL, 6); m.tube(up(.0520, .90), .0007, MUST, METAL, 6)
    for i in range(6):                                        # a painted wreath with plums, on the lid
        a = i * 1.0472; c = np.array([.030 * math.cos(a), .0524, .024 * math.sin(a)])
        with m.at(tuple(c), yaw=-math.degrees(a) + 90): [m.ball(.0075, '#4d7047', METAL, (s * .009, 0, 0), .07, 10, 5) or None for s in (-1, 1)] if i % 2 else [m.ball(.0062, '#6a3b66', METAL, (0, 0, 0), .16, 12, 6), m.ball(.0045, '#7d4c78', METAL, (.008, 0, .002), .16, 12, 6)]
    with m.at((0, -.010, .0579), pitch=90): cut_ = np.array(rounded([(-.018, -.050, 1), (.018, -.050, 1), (.021, 0), (.018, .050, 1), (-.018, .050, 1), (-.021, 0)], 5)); [m.at(roll=90).__enter__(), cut(m, cut_, .0010, .0003, '#efe2c2', CLOTH), m.stack.pop()]
    for i, (w, z) in enumerate(((.066, -.010), (.050, -.001), (.058, .008))): P = [((x - .5) * w, -.010 - z + .0016 * math.sin(x * 38 + i) * (1 - .4 * math.sin(x * 9)), .0586) for x in np.linspace(0, 1, 60)]; m.tube(P, .0005, '#3a2c3c', PLAIN, 4)          # her mother's writing
    m.box((.030, .020, .0030), BRASS, METAL, .001, pos=(0, .0300, .0618), fine=True); m.ball(.0042, BRASS, METAL, (0, .0260, .0645), seg=14, rings=9)
    for x in (-.045, .045): m.tube([(x - .012, .0290, -.0615), (x + .012, .0290, -.0615)], .0030, BRASS, METAL, 10); m.box((.022, .016, .0016), BRASS, METAL, .0004, pos=(x, .020, -.0590), fine=True)
    rng = np.random.default_rng(5)
    for _ in range(9): s = rng.choice([-1, 1]); m.ball(rng.uniform(.0014, .0030), '#6f6a62', METAL, (s * .0848, rng.uniform(-.036, .020), rng.uniform(-.03, .03)), .9, 7, 5)        # chips
@part
def bell(m):                   # school hand bell, held by the handle
    pr.turned(m, [(0, .0585), (.0060, .0580), (.0110, .0555), (.0140, .0500), (.0145, .0440), (.0125, .0380), (.0095, .0345), (.0095, .0325), (.0120, .0310), (.0120, .0290), (.0100, .0275), (.0125, .0150), (.0142, -.0020), (.0138, -.0200), (.0112, -.0380), (.0100, -.0440), (.0130, -.0460), (.0130, -.0490), (.0108, -.0510), (.0108, -.0530)], '#6e3520', 30)
    m.lathe([(.0112, -.0520), (.0124, -.0525), (.0124, -.0580), (.0150, -.0600), (.0165, -.0625), (.0150, -.0650), (.0120, -.0665), (0, -.0665)], BRASS, METAL, 34)
    m.lathe([(0, -.0640), (.0120, -.0650), (.0220, -.0680), (.0305, -.0745), (.0350, -.0840), (.0375, -.0960), (.0395, -.1100), (.0425, -.1240), (.0475, -.1390), (.0550, -.1540), (.0620, -.1640), (.0665, -.1690), (.0680, -.1725), (.0665, -.1750), (.0640, -.1748), (.0600, -.1700), (.0520, -.1560), (.0445, -.1400), (.0390, -.1200), (.0355, -.0980), (.0310, -.0840), (.0200, -.0760), (0, -.0740)], BRASS, METAL, 60)
    for y, R in ((-.0905, .0368), (-.0935, .0373), (-.1430, .0494), (-.1465, .0510)): m.lathe([(R - .001, y - .0008), (R + .0006, y - .0005), (R + .0006, y + .0005), (R - .001, y + .0008)], '#a87a2c', METAL, 48)
    a = np.linspace(0, 6.28318, 145); m.tube(np.stack([(.0432 + .0010 * np.sin(a * 12)) * np.cos(a), -.1235 + .0035 * np.sin(a * 12), (.0432 + .0010 * np.sin(a * 12)) * np.sin(a)], 1), .0007, '#8c6420', METAL, 5)
    m.tube(ring(.0045, 17, 'xy', (0, -.0800, 0)), .0013, IRON, METAL, 7); m.tube([(0, -.0840, 0), (0, -.1100, 0), (.002, -.1550, 0)], [.0018, .0016, .0022], IRON, METAL, 9); m.ball(.0125, IRON2, METAL, (.002, -.1610, 0), 1.0, 22, 14)
@part
def churchbell(m):             # hangs from the origin and turns about x
    V, G = '#7d7a4e', '#9a8a4c'
    m.box((1.96, .24, .26), WOODD, WOOD, .03, pos=(0, .10, 0), fine=True); m.box((.70, .30, .24), WOODD, WOOD, .04, pos=(0, .34, 0), fine=True)
    for s in (-1, 1):
        m.tube([(s * .97, 0, 0), (s * 1.12, 0, 0)], .038, '#57504a', METAL, 16)
        for x in (.17, .30, .88): m.box((.05, .30 if x > .5 else .62, .285), '#45403a', METAL, .006, pos=(s * x, .10 if x > .5 else .20, 0), fine=True)
        for x in (.17, .30):
            for z in (-.146, .146): m.ball(.018, '#57504a', METAL, (s * x, .42, z), .7, 10, 6)
    for a in range(6):
        with m.at((0, -.02, 0), yaw=a * 60 + 30): m.tube([(.05, -.19, 0), (.17, -.16, 0), (.19, -.07, 0), (.11, .00, 0), (.03, .01, 0)], .030, G, METAL, 9)
    prof = [(0, -.155), (.16, -.158), (.235, -.175), (.285, -.215), (.312, -.275), (.326, -.40), (.342, -.55), (.372, -.70), (.425, -.84), (.505, -.96), (.592, -1.055), (.625, -1.105), (.622, -1.125), (.600, -1.130), (.560, -1.100), (.470, -.985), (.385, -.85), (.335, -.70), (.306, -.55), (.290, -.40), (.270, -.275), (.18, -.215), (0, -.205)]
    m.lathe(prof, V, METAL, 56, flip=None)
    for y, R in ((-.292, .3175), (-.318, .3195), (-.415, .331), (-.440, .3335), (-.800, .4095), (-.822, .4195), (-.985, .5305), (-1.010, .553)): m.lathe([(R - .004, y - .009), (R + .008, y - .006), (R + .008, y + .006), (R - .004, y + .009)], G, METAL, 56)
    for k in range(18):                                       # a band of small fish, nose to tail
        a = k * 2 * math.pi / 18; R = .332
        with m.at((R * math.sin(a), -.367, R * math.cos(a)), yaw=math.degrees(a)):
            m.ball(1.0, G, METAL, (0, 0, 0), 1, 10, 6); j = len(m.P) - 1; c = m.point((0, 0, 0)); Rt = m.stack[-1][0]; m.P[j] = c + ((m.P[j] - c) @ Rt * (.040, .013, .008)) @ Rt.T
            t = [(-.034, 0, .004), (-.056, .015, .004), (-.056, -.015, .004)]; m.tris([t], [[(0, 0, 1)] * 3], G, METAL)
    y = np.linspace(0, 2 * math.pi, 49)                       # the wheel the rope runs round
    m.tube(np.stack([np.full(49, .70), .62 * np.cos(y), .62 * np.sin(y)], 1), .030, WOODC, WOOD, 9)
    for k in range(6): a = k * math.pi / 3; m.tube([(.70, 0, 0), (.70, .61 * math.cos(a), .61 * math.sin(a))], .022, WOODC, WOOD, 7)
@part
def clapper(m):
    m.tube([(0, 0, 0), (0, -.45, 0), (0, -.80, 0)], [.020, .017, .026], '#45403a', METAL, 10); m.ball(.088, '#57504a', METAL, (0, -.855, 0), 1.05, 20, 14); m.tube([(0, -.93, 0), (0, -1.02, 0)], .028, '#45403a', METAL, 10)
@part
def clock(m):                  # mantel clock
    W1, W2, INK = '#7a3f22', '#5a2c17', '#241c18'; arch = lambda w, y0, yc, r_: np.array([(-w, y0), (w, y0)] + [(w * math.cos(t), yc + r_ * math.sin(t)) for t in np.linspace(0, math.pi, 25)])
    base = lambda w, h, d, y, c: m.box((w, h, d), c, WOOD, min(h * .32, .006), pos=(0, y, 0), fine=True)
    base(.262, .016, .122, -.1270, W2); base(.246, .014, .110, -.1120, W1); base(.232, .010, .100, -.1000, W2)
    with m.at(yaw=-90): cut(m, arch(.1010, -.0960, .0350, .0790), .0860, .0030, W1, WOOD); cut(m, arch(.1080, .0300, .0340, .0830)[2:], .0920, .0030, W2, WOOD)
    base(.2230, .0050, .0960, .0290, W2); base(.2180, .0040, .0935, .0250, W1)          # the hood sits on a moulding
    for s in (-1, 1):                                         # pillars, feet, handles
        with m.at((s * .0920, -.0950, .0440)): m.box((.0250, .0125, .0220), W2, WOOD, .0016, pos=(0, .1238, 0), fine=True); pr.turned(m, [(.0100, 0), (.0100, .004), (.0078, .008), (.0062, .012), (.0072, .050), (.0062, .100), (.0080, .106), (.0100, .110), (.0100, .118), (0, .118)], W2, 20); m.lathe([(.0080, .012), (.0090, .013), (.0090, .016), (.0078, .017)], BRASS, METAL, 20); m.lathe([(.0072, .098), (.0088, .099), (.0088, .102), (.0074, .103)], BRASS, METAL, 20)
        for z in (-.045, .045):
            with m.at((s * .112, -.1350, z)): m.lathe([(0, -.0130), (.0060, -.0125), (.0105, -.0080), (.0115, -.0020), (.0090, .0020), (.0110, .0040), (.0110, .0060), (0, .0060)], BRASS, METAL, 22)
        with m.at((s * .1010, .0050, 0), roll=-90 * s): m.lathe([(.0130, 0), (.0110, .0030), (.0050, .0050), (0, .0060)], BRASS, METAL, 20)
        sweep(m, pr.curve([(s * .1040, .0060, -.0120), (s * .1100, -.0060, -.0145), (s * .1120, -.0200, 0), (s * .1100, -.0060, .0145), (s * .1040, .0060, .0120)], 6), .0018, BRASS, seg=10)
    with m.at((0, .1160, 0)): m.lathe([(.0150, 0), (.0160, .004), (.0080, .008), (.0060, .014), (.0110, .020), (.0125, .027), (.0090, .034), (.0030, .040), (0, .044)], BRASS, METAL, 26)
    with m.at((0, .0230, .0462), pitch=90):
        m.lathe([(.0600, .0010), (.0600, .0045), (.0625, .0050), (.0660, .0085), (.0705, .0090), (.0730, .0060), (.0735, 0)], BRASS, METAL, 60); m.lathe([(.0602, .0021), (.0560, .0022), (0, .0023)], '#ece1c4', PLAIN, 60); m.lathe([(.0250, .0025), (.0240, .0029), (.0232, .0025)], BRASS, METAL, 40)
        for i in range(60): a = i * math.pi / 30; m.box((.0007 if i % 5 else .0014, .0003, .0022 if i % 5 else .0034), INK, PLAIN, 0, pos=(.0560 * math.sin(a), .0026, -.0560 * math.cos(a))) if False else m.tube([(.0545 * math.sin(a), .0027, -.0545 * math.cos(a)), ((.0565 if i % 5 else .0580) * math.sin(a), .0027, -(.0565 if i % 5 else .0580) * math.cos(a))], .0003 if i % 5 else .0006, INK, PLAIN, 4)
        for i, n in enumerate(['XII', 'I', 'II', 'III', 'IIII', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI']):
            a = i * math.pi / 6
            with m.at((.0440 * math.sin(a), .0027, -.0440 * math.cos(a)), yaw=-math.degrees(a)):
                wd = [{'I': .0026, 'V': .0056, 'X': .0056}[c] for c in n]; x = -sum(wd) / 2
                for c, w in zip(n, wd):
                    for x0, x1 in {'I': ((.5, .5),), 'V': ((.08, .5), (.5, .92)), 'X': ((.08, .92), (.92, .08))}[c]: q0, q1 = (-.0055, .0055); m.tube([(x + x0 * w, 0, q0), (x + x1 * w, 0, q1 if c != 'V' or x0 < .5 else q1)] if not (c == 'V' and x0 >= .5) else [(x + .5 * w, 0, q1), (x + .92 * w, 0, q0)], .00055 if x0 <= x1 else .0009, INK, PLAIN, 4)
                    x += w
        m.lathe([(0, .0075), (.0026, .0070), (.0034, .0050), (.0034, .0030)], BRASS, METAL, 18); [m.lathe([(0, 0)], BRASS) for _ in ()]
        for x in (-.0140, .0140): m_ = m.at((x, .0028, .0165)); m_.__enter__(); m.lathe([(.0036, 0), (.0030, .0010), (.0018, .0010), (.0016, .0002), (0, .0002)], '#2b2014', METAL, 16); m_.__exit__()
    sweep(m, [(-.048, -.076, .0436), (-.030, -.083, .0436), (-.012, -.074, .0436), (0, -.080, .0436), (.012, -.074, .0436), (.030, -.083, .0436), (.048, -.076, .0436)], .0012, BRASS, seg=7)          # inlay under the dial
    with m.at((0, .010, -.0462), pitch=-90): m.lathe([(0, .0030), (.0480, .0030), (.0520, .0010), (.0520, -.001)], '#8a6a34', METAL, 40)
def spade(m, l, w):           # a clock's hand in blued steel, pointing at twelve and turning about its own middle
    with m.at(pitch=90): m.tube([(0, 0, .010), (0, 0, -l * .62)], [.0007, .0006], '#1d2a4a', METAL, 6); m.tube([(0, 0, -l * .60), (0, 0, -l * .70), (0, 0, -l * .80), (0, 0, -l)], [.0006, w, w * .55, .0002], '#1d2a4a', METAL, 8, flat=.25)
@part
def clock_hour(m): spade(m, .0270, .0034)
@part
def clock_minute(m): spade(m, .0480, .0026)
@part
def cornet(m):                 # held at the valves; mouthpiece towards the player (+z)
    SIL, LAQ = '#c9c8c0', '#c39238'; r_ = .0058; xb, xl = -.0205, .0205; lo = -.066
    arc = lambda c, a0, a1, R, n=13: [(0, c[0] + R * math.sin(math.radians(q)), c[1] + R * math.cos(math.radians(q))) for q in np.linspace(a0, a1, n)]; mv = lambda P, x0, x1: [(x0 + (x1 - x0) * i / max(1, len(P) - 1), y, z) for i, (_, y, z) in enumerate(P)]; T_ = lambda P, r=r_, c=LAQ: m.tube(P, r, c, METAL, 16)
    fer = lambda p, q, r=r_: m.tube([p, tuple(np.array(p) * .75 + np.array(q) * .25), tuple(np.array(p) * .25 + np.array(q) * .75), q], [r * 1.12, r * 1.24, r * 1.24, r * 1.12], SIL, METAL, 18)
    # leadpipe: forward along the right, down round the tuning slide, back into the third valve
    T_([(xl, 0, .1500), (xl, 0, -.0800)]); T_(mv(arc((-.033, -.0800), 90, 270, .033, 25), xl, xl)); T_([(xl, lo, -.0800), (xl, lo, .0200), (xl * .8, lo, .0290), (.0100, lo, .0310)]); fer((xl, 0, -.050), (xl, 0, -.078)); fer((xl, lo, -.050), (xl, lo, -.078)); m.tube([(xl, -.004, -.108), (xl, -.062, -.108)], .0018, LAQ, METAL, 8)
    m.tube([(xl, lo - .004, -.094), (xl, lo - .012, -.094)], .0034, LAQ, METAL, 12); m.tube([(xl, lo - .0125, -.100), (xl, lo - .0135, -.074)], .0013, LAQ, METAL, 7); m.ball(.0038, '#6b4a2a', CLOTH, (xl, lo - .0125, -.0945), .6, 10, 6)            # water key
    # bell: out of the first valve, back, up, and forward over the left hand
    T_([(-.0100, lo, -.0300), (xb * .8, lo, -.0270), (xb, lo, -.0180), (xb, lo, .0700)], .0060); T_(mv(arc((-.033, .0700), 270, 90, .033, 25), xb, xb) if False else [(xb, y, .0700 + (z - .0700)) for _, y, z in arc((-.033, .0700), -90, 90, .033, 25)], np.linspace(.0060, .0064, 25)); T_([(xb, 0, .0700), (xb, 0, -.0400)], [.0064, .0072]); fer((xb, lo, .046), (xb, lo, .070)); fer((xb, 0, .046), (xb, 0, .070), .0064)
    with m.at((xb, 0, -.0400), pitch=-90): m.lathe([(.0072, 0), (.0082, .040), (.0100, .080), (.0128, .115), (.0170, .145), (.0232, .170), (.0320, .190), (.0430, .2040), (.0530, .2120), (.0590, .2155), (.0608, .2175), (.0612, .2195), (.0600, .2210), (.0580, .2200), (.0520, .2140), (.0415, .2050), (.0305, .1900), (.0215, .1690), (.0155, .1440), (.0110, .1100), (.0060, .0600), (0, .0590)], LAQ, METAL, 64); m.lathe([(.0098, .1000), (0, .1002)], '#1a1209', PLAIN, 24)
    a = np.linspace(0, 6.28318, 97); [m.tube(np.stack([xb + R * np.cos(a), R * np.sin(a), a * 0 - .04 - y], 1), .0004, '#8a6420', METAL, 5) for R, y in ((.0273, .1790), (.0287, .1820))]
    # three valves: casings, caps, pearl buttons, and the crooks each one lets in
    for i in range(3):
        z = -.0290 + i * .0290
        with m.at((0, -.0350, z)):
            m.lathe([(0, -.0560), (.0050, -.0560), (.0060, -.0540), (.0100, -.0520), (.0132, -.0510), (.0136, -.0490), (.0136, -.0440), (.0126, -.0430), (.0122, -.0420), (.0122, .0380), (.0126, .0390), (.0136, .0400), (.0136, .0450), (.0130, .0470), (.0080, .0490), (.0060, .0510), (0, .0510)], LAQ, METAL, 34)
            for k in range(28): q = k * 6.28318 / 28; [m.box((.0009, .0036, .0009), '#9a7028', METAL, .0002, pos=(.0137 * math.cos(q), y, .0137 * math.sin(q))) for y in (-.0465, .0425)]
            d = (.0, .0, .0)[i]; m.lathe([(.0032, .0500), (.0032, .0630 - d), (.0085, .0640 - d), (.0096, .0650 - d), (.0096, .0672 - d), (.0084, .0680 - d)], SIL, METAL, 26); m.lathe([(.0086, .0678 - d), (.0080, .0686 - d), (0, .0689 - d)], '#efe9dc', GLASS if False else PLAIN, 26)
        if i < 2: [m.tube([(0, y, z + .010), (0, y, z + .019)], .0056, LAQ, METAL, 14) for y in (-.018, -.060)]
    for z, L, y0, y1, s in ((-.0290, .040, -.020, -.042, -1), (.0290, .062, -.022, -.046, 1)):
        c = (y0 + y1) / 2; R = (y0 - y1) / 2; P = [(.0080 * s, y0, z), (.0100 * s, y0, z + .012 * s)] + [(.0100 * s, y0, z + L * s)] + [(.0100 * s, c + R * math.sin(q), z + (L + R * math.cos(q)) * s) for q in np.linspace(1.57, -1.57, 13)][1:] + [(.0100 * s, y1, z + .012 * s), (.0080 * s, y1, z)]; T_(P, .0050); [fer((.0100 * s, y, z + L * .72 * s), (.0100 * s, y, z + L * .96 * s), .0050) for y in (y0, y1)]          # the front one runs forward, the back one back: there's no room between
    m.tube(ring(.0115, 25, 'yz', (.0100, -.0100 + .0035, .0900)), .0017, LAQ, METAL, 8); P = [(.012, -.045, .0), (.024, -.045, .0), (.030, -.045, -.004)]; T_(P, .0050); T_([(.030, -.045, -.004), (.034, -.050, -.004), (.030, -.055, -.004), (.012, -.055, 0)], .0050)
    for z in (.036, -.040): m.tube([(xb, 0, z), (xl, 0, z)], .0022, LAQ, METAL, 9); [m.lathe([(0, 0)], LAQ) for _ in ()]
    sweep(m, [(xl, .006, .0500), (xl, .016, .0510), (xl, .020, .0580), (xl, .014, .0660), (xl, .009, .0640)], .0017, LAQ, seg=8)          # hook for the little finger
    # mouthpiece, silver, brought in to the middle of the face
    T_([(xl, 0, .1480), (xl, 0, .1700), (xl * .6, 0, .1850), (0.004, 0, .1980), (0, 0, .2080)], [.0058, .0060, .0062, .0064, .0066]); fer((xl, 0, .140), (xl, 0, .165))
    with m.at((0, 0, .2060), pitch=90): m.lathe([(.0066, -.002), (.0076, 0), (.0076, .006), (.0050, .008), (.0046, .012), (.0056, .022), (.0080, .028), (.0112, .032), (.0126, .036), (.0130, .0400), (.0136, .0415), (.0136, .0432), (.0124, .0445), (.0108, .0440), (.0094, .0415), (.0070, .0350), (.0020, .0310), (0, .0305)], SIL, METAL, 40)
@part
def ironcat(m):                # a sitting cat, 30 cm, black iron, one ear chipped
    INK = '#30353a'
    def f(p):
        q = p * (1, 1, 1); s = np.abs(p[:, 0]); r = np.stack([s, p[:, 1], p[:, 2]], 1)
        d = egg(p, (0, -.070, .020), np.array([.066, .074, .070])); d = smin(d, egg(p, (0, -.005, -.012), np.array([.046, .078, .044])), .045); d = smin(d, cone(p, (0, .040, -.022), (0, .092, -.030), .033, .034), .030)      # body, chest, neck
        d = smin(d, egg(r, (.046, -.100, .012), np.array([.034, .046, .056])), .016); d = smin(d, egg(r, (.046, -.138, -.040), np.array([.018, .013, .038])), .012)                                                       # haunch and hind foot
        d = smin(d, cone(r, (.024, .000, -.040), (.024, -.128, -.066), .0190, .0125), .016); d = smin(d, egg(r, (.024, -.139, -.076), np.array([.0165, .0125, .024])), .008)                                                 # forelegs and paws
        h = egg(p, (0, .118, -.038), np.array([.047, .040, .042])); h = smin(h, egg(r, (.022, .106, -.060), np.array([.022, .017, .020])), .014); h = smin(h, egg(p, (0, .108, -.074), np.array([.016, .012, .012])), .010); h = smin(h, egg(p, (0, .096, -.066), np.array([.013, .008, .012])), .008)
        e = r - (.030, .150, -.032); c, w = math.cos(-.38), math.sin(-.38); e = np.stack([e[:, 0] * c - e[:, 1] * w * -1, e[:, 0] * w * -1 * -1 + e[:, 1] * c, e[:, 2]], 1); t = np.clip((e[:, 1] + .02) / .055, 0, 1); ear = np.sqrt((e[:, 0] / 1.0) ** 2 + (e[:, 2] * 1.7) ** 2) - .0195 * (1 - t) - .0030; ear = smax(ear, np.maximum(e[:, 1] - .033, -.022 - e[:, 1]), .004); ear = smax(ear, -(np.sqrt((e[:, 0]) ** 2 + ((e[:, 2] + .012) * 1.5) ** 2 + ((e[:, 1] + .002) * .62) ** 2) - .0125), .004)
        chip = np.linalg.norm((p - (-.052, .186, -.032)) / (1, 1, 1.6), axis=1) - .0135; ear = smax(ear, -np.where(p[:, 0] < 0, chip, 1.0), .002); h = smin(h, ear, .009); d = smin(d, h, .020)
        a = np.linspace(-.5, 3.5, 11); tail = np.full(len(p), 1.0); P = [(.080 * math.cos(q - .9) * 1.02, -.139, .030 - .088 * math.sin(q - .9) * 1.0) for q in np.linspace(-.95, 1.95, 9)]
        for i in range(8): tail = np.minimum(tail, cone(p, P[i], P[i + 1], .0140 - .0004 * i, .0140 - .0004 * (i + 1)))
        d = smin(d, tail, .010); d = smax(d, -.1505 - p[:, 1], .003); eye = np.linalg.norm((r - (.0205, .1215, -.0745)) / (1, 1, 1), axis=1) - .0088; return smax(d, -eye, .003)
    def g(p):                                                 # cast lines: toes, mouth, whisker beds, a seam where the mould met
        s = np.abs(p[:, 0]); L = lambda v, w: np.exp(-(v / w) ** 2); w = np.zeros(len(p))
        w += .0011 * (p[:, 1] < -.128) * (p[:, 2] < -.082) * (L(s - .0180, .0011) + L(s - .0245, .0011) + L(s - .0310, .0011)); w += .0012 * (p[:, 2] < -.078) * (L(p[:, 0], .0010) * (np.abs(p[:, 1] - .1005) < .004) + L(p[:, 1] - .0975 - 3.2 * np.maximum(s, 0) * 0 + .25 * s - s * s * 30, .0010) * (s < .015))
        w += .0010 * (np.abs(p[:, 1] - .02) < .06) * L(np.sin(p[:, 1] * 260 + s * 80), .22) * (p[:, 2] < -.03) * (s < .030) * .5; return f(p) + w + (fbm(p * 60, 3) - .5) * .0020 - .0004 * L(p[:, 0], .0012) * (p[:, 2] > 0)
    def col(p, n): c = np.broadcast_to(rgb(INK), p.shape) * (.75 + .6 * fbm(p * 26, 3))[:, None]; rust = np.clip(fbm(p * 18 + 9, 3) * 3.4 - 2.0 + .5 * (p[:, 1] < -.12), 0, 1)[:, None]; return c * (1 - rust * .75) + rgb('#7a452b') * rust * .75
    sculpt(m, f, (-.125, -.16, -.115), (.125, .20, .13), .0034, col, METAL, g)
    for s in (-1, 1):
        m.ball(.0098, '#d9b13c', PLAIN, (s * .0200, .1212, -.0700), 1, 20, 12)
        with m.at((s * .0207, .1214, -.0801), pitch=-90): j = len(m.P); m.lathe([(0, .0006), (.0052, .0004), (.0056, -.0010)], '#14110c', PLAIN, 16); m.warp(lambda p, s=s: p * (1, 1, 1) + np.stack([(p[:, 0] - s * .0207) * -.62, p[:, 1] * 0, p[:, 2] * 0], 1), j)
        for k in range(3): m.tube([(s * .0170, .1040 - k * .0035, -.0790), (s * .0330, .1055 - k * .0055, -.0800), (s * .0480, .1045 - k * .0085, -.0740)], [.0008, .0006, .0003], '#8d8f8c', METAL, 5)
    m.ball(.0062, '#a8685c', PLAIN, (0, .1125, -.0850), .72, 14, 8); a = np.linspace(0, 6.28318, 49); m.tube(onto(lambda p: f(p) - .0008, np.stack([.050 * np.cos(a), .0660 + .006 * np.sin(a), -.026 + .050 * np.sin(a)], 1), 10), .0036, RED, CLOTH, 9); c = onto(f, np.array([[0, .058, -.09]]), 10)[0]; m.ball(.0088, BRASS, METAL, (0, c[1] - .004, c[2] - .006), 1, 20, 12); m.box((.0100, .0012, .0022), '#1b140a', PLAIN, 0, pos=(0, c[1] - .0085, c[2] - .0135))
def letter(who):
    """A letter on whatever paper its writer had. tools/hand.py writes on it."""
    W, H = .075, .105; paper = SHEETS[who]['paper']; s_ = 1 if who % 2 == 0 else -1; TOP, FOOT = [(.17, .12), (.13, -.07), (.10, .15), (-.06, .14), (.16, .10), (.20, .13)][who]
    torn = {0: ('top',), 5: ('top', 'right', 'bottom')}.get(who, ())
    def sheet(m):
        rng = np.random.default_rng(40 + who); c = rgb(paper)
        def edge(t, k): return (fbm(np.stack([t * 60 + k * 9, t * 0 + who, t * 0], -1), 3) - .5) * .009 + (fbm(np.stack([t * 420 + k * 5, t * 0, t * 0], -1), 1) - .5) * .0022
        def lie(x, y, dz=0.0):                               # folded in three once, and opened again; a corner that has been in a pocket; edges that wave
            z = dz + .0007 * np.cos(y * 45) + .0011 * np.clip(np.abs(x) / W - .85, 0, 1) * 6.6 * np.sin(y * 70 + who) + .0008 * np.sin(x * 38 + y * 21 + who * 2)
            for t, k in ((y - .035, TOP), (-y - .035, FOOT)): t = .0011 * np.logaddexp(0, t / .0011); z = z + k * t * (1 - 3.2 * t)
            for a, b, long, R in ((s_ * .78, -.62, .034, .024), (-s_ * .60, .80, .017, .021)):          # rolled round a finger, not bent
                q = np.maximum(x * a + y * b - (W * abs(a) + H * abs(b) - long), 0); g = R * np.sin(q / R) - q; x, y, z = x + a * g, y + b * g, z + R * (1 - np.cos(q / R))
            return np.stack([x, y, z], -1)
        def f(u, v, dz=0.0):
            x, y = (u - .5) * 2 * W, H - v * 2 * H
            if 'top' in torn: y = y - np.clip(1 - v * 6, 0, 1) * (.004 + edge(u, 1))
            if 'bottom' in torn: y = y + np.clip(v * 6 - 5, 0, 1) * (.004 + edge(u, 2))
            if 'right' in torn: x = x - np.clip(u * 6 - 5, 0, 1) * (.003 + edge(v, 3))
            return lie(x, y, dz)
        def tone(V):
            x, y = V[..., 0], V[..., 1]; n1 = fbm(np.stack([x * 30, y * 30, x * 0 + who * 7.], -1), 3); n2 = fbm(np.stack([x * 260, y * 260, x * 0 + who], -1), 2); rim = np.minimum(W - np.abs(x), H - np.abs(y))
            k = 1 + .10 * (n1 - .5) + (.30 if who == 5 else .05) * (n2 - .5) - .16 * np.exp(-rim / .007) * (.4 + n1)
            for yc in (.035, -.035): k = k - (.10 + .16 * n2) * np.exp(-((y - yc) / .0011) ** 2) + .05 * np.exp(-((y - yc - .0022) / .0016) ** 2); k = k - .05 * np.clip((np.abs(y) - .035) / .004, 0, 1)
            return c * k[..., None]
        m.grid(f, 74, 114, tone, PLAIN, True, solid=False)
        def rule(x0, y0, x1, y1, w, col, by=1.0):            # printed lines follow the paper
            n = 40; t = np.linspace(0, 1, n + 1); x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t; dx, dy = (0, w / 2) if abs(x1 - x0) > abs(y1 - y0) else (w / 2, 0); A, B = lie(x - dx, y - dy, .00035), lie(x + dx, y + dy, .00035); T = np.concatenate([np.stack([A[:-1], A[1:], B[1:]], 1), np.stack([A[:-1], B[1:], B[:-1]], 1)]); e = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0])[:, 2] < 0; T[e] = T[e][:, ::-1]
            m.tris(T, np.tile((0., 0., 1.), (len(T), 3, 1)), c + (rgb(col) - c) * by, PLAIN, 0.0, False)
        if SHEETS[who]['rule']:
            y0, dy = SHEETS[who]['rule']
            for y in np.arange(y0, -101, -dy) / 1e3: rule(-W + .001, y, W - (.001), y, .00042, '#6f93b4', .60)
        if who == 0:                                         # out of the ferry's log: columns, and what the binding tore
            for x in (.040, .057): rule(x, -.103, x, .088, .00045, '#b4604e', .55)
            rule(-W + .001, .086, W - .001, .086, .0008, '#6f93b4', .7)
        if who == 2: rule(-.058, -.103, -.058, .103, .0005, '#b4503e', .75)
        if who == 3:                                         # airmail: stripes round the edge
            for k in range(44):
                q = k / 44 * (4 * (W + H)); w = .0052
                for t0 in (0,):
                    def at(q):
                        q = q % (4 * (W + H))
                        if q < 2 * W: return np.array([-W + q, H]), np.array([0, -1.])
                        q -= 2 * W
                        if q < 2 * H: return np.array([W, H - q]), np.array([-1., 0])
                        q -= 2 * H
                        if q < 2 * W: return np.array([W - q, -H]), np.array([0, 1.])
                        return np.array([-W, -H + q - 2 * W]), np.array([1., 0])
                    (a, na), (b, nb), (d, nd), (e, ne) = at(q), at(q + w), at(q + w + .0026), at(q + .0026)
                    if (na != ne).any() or (nb != nd).any() or (na != nb).any(): continue
                    P = np.array([a, b, d + nd * .0042, e + ne * .0042]); P = lie(P[:, 0], P[:, 1], .0004); T = P[[[0, 1, 2], [0, 2, 3]]]
                    if np.cross(T[0, 1] - T[0, 0], T[0, 2] - T[0, 0])[2] < 0: T = T[:, ::-1]
                    m.tris(T, np.tile((0., 0., 1.), (2, 3, 1)), rgb(('#b5483c', '#3f6f9e')[k % 2]), PLAIN, 0.0, False)
        if who == 4:                                         # manuscript paper: two staves at the foot, and the tune he never played
            for y0 in (-.066, -.088):
                for k in range(5): rule(-W + .006, y0 - k * .0024, W - .006, y0 - k * .0024, .00034, '#4a4030', .75)
            for x in (-W + .006, W - .006):
                for y0 in (-.066, -.088): rule(x, y0 - .0096, x, y0, .0006, '#4a4030', .8)
            ink = rgb('#2b2a33')
            for y0, tune in ((-.066, (0, 2, 4, 7, 4, 5, 2, 0)), (-.088, (4, 5, 7, 9, 7))):
                for i, n in enumerate(tune):
                    x, y = -.052 + i * .0145, y0 - .0096 + n * .0012; t = np.linspace(0, 6.2832, 11); mid, R = lie(np.array(x), np.array(y), .0005), lie(x + .0019 * np.cos(t) + .0006 * np.sin(t), y + .0013 * np.sin(t), .0005)
                    m.tris(np.stack([np.tile(mid, (10, 1)), R[:-1], R[1:]], 1), np.tile((0., 0., 1.), (10, 3, 1)), ink, PLAIN, 0.0, False); up = 1 if n < 5 else -1
                    rule(x + up * .0018, y, x + up * .0018, y + up * .0088, .00036, '#2b2a33')
    sheet.__name__ = f'letter{who}'; return sheet
for who in range(6): part(letter(who))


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
def lug(m, y, z): m.box((.036, .10, z - .05), IRON2, METAL, .006, pos=(0, y, (z + .05) / 2), solid=False); m.box((.050, .16, .03), IRON2, METAL, .006, pos=(0, y, .075), solid=False); bar(m, (-.055, y, z), (.055, y, z), .030, BRASS, 10)

def ram(m, a, b, r, out=.55):                                # a hydraulic ram: brass-ringed barrel, bright rod, an eye each end
    a, b = np.array(a, float), np.array(b, float); c = a + (b - a) * out; bar(m, a, c, r, ENAM, 10); bar(m, c, b, r * .5, '#aab4b8', 8); d = (b - a) / np.linalg.norm(b - a)
    for p in (a + d * .03, c - d * .02): m.tube([p - d * .02, p + d * .02], r * 1.22, BRASS, METAL, 10, solid=False)
    for p in (a, b): m.ball(r * 1.05, IRON, METAL, tuple(p), seg=8, rings=6, solid=False)

@part
def h_body(m):                 # origin at the hips' centre
    rng = np.random.default_rng(8)
    def S(a, t, o=0.0):                                       # the hull: a round it from the right side up, t 0 front to 1 tail, o off the skin
        z = 2 * t - 1; q = np.sqrt(np.clip(1 - z * z, 0, 1)); w, h = .62 * (1 - .55 * t * t), .5 - .22 * t; return np.stack([np.cos(a) * (q * w + o), np.sin(a) * (q * h + o) + .14 * t * t + .05, z * 1.25 + .15], -1)
    j = len(m.P); m.grid(lambda u, v: S(u * 6.28318, .004 + v * .992), 28, 16, lambda V: np.where(V[..., 1:2] < .02, rgb('#273142'), rgb('#8c9396')), METAL, solid=False); pr.point_out(m, (0, .08, .15))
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
    for x, y, z in ((-.32, -.58, -.40), (.32, -.58, -.40), (0, -.58, .62)):              # and what its rams push against
        x, z = x * .45, z * .45; m.tube([(x * .9, -.48, z * .9), (x, y, z)], [.07, .045], IRON2, METAL, 8, solid=False); m.ball(.052, BRASS, METAL, (x, y, z), seg=10, rings=7, solid=False)
    for q in (-.10, -.03, .04, .11): sweep(m, [(q, -.36, -.30), (q * 1.4, -.30, -.62), (q * 1.2, -.05, -1.02), (q * .8, .12, -1.10)], .014, [IRON, '#2a2f33', RED, IRON][int(q * 14.3 + 1.5)], CLOTH, 6)          # hoses up to the neck
    for k in range(5): a = 1.5708 + (k - 2) * .30; q = S(np.array(a), np.array(.90), .02); sweep(m, [tuple(q), tuple(q + (math.cos(a) * .05, .03, .30)), tuple(q + (math.cos(a) * .16, -.02 - .05 * abs(k - 2), .66 - .05 * abs(k - 2)))], [.03, .040, .008], STEEL if k % 2 else '#2c3338', seg=6)      # tail
    # a wicker creel on its back, for what it has picked up
    with m.at((0, .34, .34)):
        for i in range(18): a = i * 6.28318 / 18; m.tube([(.25 * math.cos(a), 0, .25 * math.sin(a)), (.355 * math.cos(a), .50, .355 * math.sin(a))], .011, '#8a6a3c', CLOTH, 4, solid=False)
        m.lathe([(0, .02), (.245, .02), (.345, .49)], '#6b5230', CLOTH, 18, solid=False); m.lathe([(.335, .49), (.235, .05), (0, .05)], '#5a4528', CLOTH, 18, solid=False, flip=False)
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
        sweep(m, [(s * .17, -.10, .0), (s * .20, -.20, -.14), (s * .13, -.29, -.24), (s * .055, -.30, -.30)], .022, IRON2, seg=7)          # what the jaws hang from
    bar(m, (-.075, -.30, -.30), (.075, -.30, -.30), .030, BRASS, 10)
@part
def h_beak(m):                 # one jaw, hinged at the origin, along -z; the other is turned over
    j = len(m.P); m.tube([(0, .0, .02), (0, .01, -.4), (0, -.005, -.8), (0, -.035, -1.12)], [.07, .055, .032, .006], IRON, METAL, 10); m.warp(lambda p: p * (.7, 1, 1), j); sweep(m, [(0, .055, -.05), (0, .06, -.4), (0, .035, -.75)], .015, RED, seg=6)
@part
def h_eye(m):                  # the lens
    with m.at((0, .02, -.24), pitch=-90): m.lathe([(.245, .165), (.15, .2)], '#c4540f', GLOW, 24, crease=90); m.lathe([(.15, .2), (.08, .211), (0, .215)], '#ffffff', GLOW, 24, crease=90)
@part
def h_eye_out(m):              # the lens with nothing behind it
    with m.at((0, .02, -.24), pitch=-90): m.lathe([(.245, .165), (.15, .2), (.08, .211), (0, .215)], '#33261a', GLASS, 24, crease=90)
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
    drum(m, .15, .17, IRON2, BRASS); lattice(m, -.10, -1.86, .105, .060, 7); m.tube([(0, -.08, 0), (0, -.60, 0), (0, -1.88, 0)], [.052, .060, .036], '#2a3036', METAL, 10)
    for y, w in ((-.14, .122), (-.98, .098), (-1.84, .078)): m.box((w * 2, .05, w * 2), IRON2, METAL, .008, pos=(0, y, 0), solid=False)
    m.box((.16, .30, .012), ENAM, METAL, .004, pos=(0, -.44, -.112), solid=False); m.box((.10, .05, .014), RED, METAL, .003, pos=(0, -.38, -.114), solid=False)           # a number plate, painted out
    sweep(m, [(.11, -.12, .02), (.15, -.5, .03), (.12, -1.2, .02), (.10, -1.90, .02)], .014, RED, CLOTH, 6)
    m.warp(lambda p: p * (1.40, 1, 1.40))                        # stout enough to read against the sky from across the square
    for y in (-.70, -.90): lug(m, y, .24)                        # where the rams from the hull and to the shin take hold
@part
def h_shin(m):                 # 3.3 long, along -y; the knee is what to shoot
    m.ball(.165, RED, METAL, (0, 0, 0), 1, 22, 14); drum(m, .105, .20, BRASS, RED, 5)
    m.lathe([(.169, -.012), (.176, 0), (.169, .012)], IRON2, METAL, 22, solid=False)
    lattice(m, -.12, -1.42, .082, .040, 6, r=.011); m.tube([(0, -.10, 0), (0, -.55, 0), (0, -1.5, 0)], [.050, .062, .036], '#2a3036', METAL, 10)
    m.lathe([(0, -3.3), (.052, -3.29), (.056, -3.05), (.040, -2.9), (.036, -2.0), (.046, -1.50), (.060, -1.46), (.060, -1.38), (.03, -1.34)], IRON2, METAL, 14)
    m.lathe([(.058, -3.06), (.0425, -2.90), (.0385, -2.55), (.0375, -2.42)], MUD, STONE, 14, solid=False)                      # how deep the silt was
    for y in (-1.70, -2.05, -2.30): m.lathe([(.040, y - .025), (.050, y - .022), (.050, y + .022), (.040, y + .025)], ENAM if y != -2.05 else RED, METAL, 14, solid=False)
    sweep(m, [(.09, -.10, 0), (.10, -.7, 0), (.06, -1.5, 0), (.052, -2.4, 0), (.06, -3.15, 0)], .010, '#2a2f33', CLOTH, 5)
    for i, (y, a) in enumerate(((-2.36, .4), (-2.42, 2.2), (-1.52, 4.0), (-2.40, 5.1))): x, z = .045 * math.cos(a), .045 * math.sin(a); m.tube([(x, y, z), (x * 1.7, y - .13, z * 1.7), (x * 1.5, y - .34, z * 1.5)], [.013, .010, .002], WEEDC, CLOTH, 4, solid=False)
    m.warp(lambda p: p * np.stack([np.interp(-p[:, 1], [.2, .5, 1.5, 3.3], [1.30, 1.45, 1.55, 1.75])] * 3, 1) ** (1, 0, 1)); lug(m, -.28, .25)
@part
def h_barrel(m):               # a ram: this end is pinned at the origin, and the rod slides in the other, along +y
    m.lathe([(0, .0), (.034, .0), (.044, .05), (.044, .60), (.052, .605), (.052, .65), (.030, .66), (.024, .60)], ENAM, METAL, 14, solid=False)
    for y in (.09, .56): m.lathe([(.044, y - .016), (.052, y - .012), (.052, y + .012), (.044, y + .016)], BRASS, METAL, 14, solid=False)
    bar(m, (-.045, 0, 0), (.045, 0, 0), .040, IRON, 12); sweep(m, [(.040, .10, .01), (.075, .13, .015), (.080, .34, .015), (.050, .52, .01)], .010, '#2a2f33', CLOTH, 5)
@part
def h_rod(m):
    m.tube([(0, 0, 0), (0, .68, 0)], .022, '#b4bec2', METAL, 10, solid=False); m.tube([(0, .02, 0), (0, .07, 0)], .032, IRON2, METAL, 10, solid=False); bar(m, (-.045, 0, 0), (.045, 0, 0), .040, IRON, 12)
@part
def h_yoke(m):                 # what holds a hip: turns with it. The pin along x, the hull towards +z
    a = np.linspace(-1.25, 1.25, 13)
    def shell(u, v): w = -1.25 + 2.5 * v; i = np.abs(u * 5 - 2.5) > 2; R = np.where(i, .212, .225); return np.stack([(u - .5) * .56, R * np.sin(w), R * np.cos(w)], -1)
    m.grid(shell, 5, 14, IRON2, METAL, True, solid=False)
    for s in (-1, 1):
        with m.at((s * .246, 0, 0), roll=-90 * s): m.lathe([(.235, 0), (.235, .026), (.215, .040), (.12, .050), (.115, .075), (.06, .085), (0, .085)], IRON2, METAL, 28, solid=False); m.lathe([(0, .0), (.235, .0)], IRON, METAL, 28, solid=False, flip=False); bolts(m, 9, .165, .048, .016, BRASS); m.lathe([(.116, .060), (.126, .066), (.116, .072)], RED, METAL, 20, solid=False)
@part
def h_foot(m):                 # the ankle, 0.17 up; the toes are hinged in it
    drum(m, .070, .085, IRON2, BRASS, 5); m.lathe([(0, -.10), (.075, -.10), (.10, -.06), (.085, -.02), (.05, .02)], IRON, METAL, 18); m.warp(lambda p: p * (1.38, 1, 1.38))
@part
def h_toe(m):                  # one of three on a foot, along -z, origin at its hinge
    with m.at((0, .055, .05), yaw=90):                        # along +x
        P = [np.array(q) for q in ((.05, -.055, 0), (.24, -.015, 0), (.44, -.105, 0), (.585, -.140, 0))]
        for i, (w, h) in enumerate(((.062, .056), (.052, .046), (.044, .036))):
            p, q = P[i], P[i + 1]; d = q - p; L = np.linalg.norm(d)
            with m.at((p + q) / 2, roll=math.degrees(math.atan2(d[1], d[0]))): m.box((L - .01, h, w), IRON2 if i % 2 else IRON, METAL, .010, solid=False, fine=True); m.box((L * .7, .012, w * .55), ENAM if i == 0 else BRASS if i == 1 else IRON2, METAL, .003, pos=(0, h / 2 + .003, 0), solid=False)
            with m.at(q, pitch=90): m.lathe([(0, -w * .72), (h * .62, -w * .72), (h * .62, w * .72), (0, w * .72)], BRASS, METAL, 12, solid=False)
        m.tube([(.59, -.140, 0), (.66, -.142, 0), (.735, -.172, 0)], [.026, .021, .003], '#c9c2b0', METAL, 8, solid=False)          # a worn claw
        m.box((.11, .050, .078), '#2a2f33', CLOTH, .008, pos=(.455, -.149, 0), solid=False); bar(m, (.07, .02, 0), (.40, -.055, 0), .009, '#aab4b8', 6)
    m.warp(lambda p: p * (1.38, 1, 1.38))


# ---- small life ----
@part
def gull(m):
    f = lambda p: smin(smin(egg(p, (0, 0, .02), np.array([.068, .064, .170])), egg(p, (0, .030, -.165), np.array([.040, .040, .050])), .060), cone(p, (0, .012, .14), (0, .012, .25), .030, .012), .05)
    sculpt(m, f, (-.10, -.09, -.24), (.10, .09, .29), .011, lambda p, n: np.where((n[:, 1:2] > .35) & (p[:, 2:3] > -.10), rgb('#aeb8bd'), rgb('#f6f3ea')), CLOTH)
    m.tube([(0, .028, -.200), (0, .026, -.232), (0, .020, -.262), (0, .008, -.272)], [.0135, .0110, .0080, .0025], '#e5a634', PLAIN, 8); m.ball(.0035, '#c33a24', PLAIN, (0, .012, -.254), 1, 7, 5)
    for s in (-1, 1): m.ball(.0068, '#e8c858', PLAIN, (s * .033, .042, -.182), 1, 9, 6); m.ball(.0044, '#1c1a18', PLAIN, (s * .0372, .043, -.1835), 1, 8, 5); sweep(m, [(s * .022, -.050, .06), (s * .022, -.058, .14), (s * .022, -.045, .20)], [.006, .005, .004], '#dba08a', seg=6)
    for i in range(7): a = (i - 3) * .17; m.grid(lambda u, v, a=a, i=i: np.stack([np.sin(a) * (.02 + .17 * v) + (u - .5) * .042 * (1 - .3 * v), .012 - .0015 * abs(i - 3) + v * 0, .20 + np.cos(a) * .17 * v], -1), 2, 3, lambda V: np.where(V[..., 2:3] > .335, rgb('#d9dcda'), rgb('#f6f3ea')), CLOTH, True)
@part
def gull_wing(m):              # hinged at the origin, reaching +x
    bend = lambda x: (.030 * np.sin(x * 4.2), -.045 * np.sin(np.clip(x / .26, 0, 1) * 2.2) + .30 * np.clip(x - .24, 0, 1) ** 1.2)              # height, and how far back the leading edge has gone
    ln = lambda u, v: (lambda x: np.stack([x, bend(x)[0] + .014 * np.sin(v * 3.14) * (1 - u), bend(x)[1] - .012 + v * (.150 - .060 * u)], -1))(u * .60)
    col = lambda V: np.where(V[..., :1] > .52, rgb('#2f3438'), rgb('#aeb8bd')); m.grid(ln, 14, 6, col, CLOTH, True); m.grid(lambda u, v: ln(u, v) - np.stack([u * 0, u * 0 + .006, u * 0], -1), 14, 3, '#f2efe6', CLOTH, True)
    for i in range(19):                                       # flight feathers, long and black at the tip
        x = .04 + .56 * (i / 18); y, z = bend(np.array(x)); out = np.clip((i - 9) / 9, 0, 1); L = .115 + .16 * out ** 1.1; a = 1.02 * out; z = z + .085 - .04 * out; w = .038 - .008 * out
        m.grid(lambda u, v, x=x, y=y, z=z, a=a, L=L, w=w, i=i: np.stack([x + np.sin(a) * L * v + (u - .5) * w * np.cos(a) * (1 - .5 * v ** 3), y - .002 * (i % 2) - .010 * v * v + v * 0, z + np.cos(a) * L * v - (u - .5) * w * np.sin(a) * (1 - .5 * v ** 3)], -1), 2, 4, lambda V, i=i: np.where((V[..., :1] > .585) , rgb('#24282b'), np.where(V[..., :1] > .50, rgb('#5d676d'), rgb('#dfe2df') if i % 2 else rgb('#cfd5d5'))), CLOTH, True)
@part
def gull_sit(m):               # the same bird with its wings folded; y = 0 is what it stands on
    up = np.array([0, .165, 0]); lean = lambda p: (lambda c, s_, q: np.stack([q[:, 0], q[:, 1] * c + q[:, 2] * s_, q[:, 2] * c - q[:, 1] * s_], 1))(math.cos(.24), math.sin(.24), p - up)          # its chest is higher than its tail
    def f(p):
        q = lean(p); body = egg(q, (0, 0, .015), np.array([.070, .066, .150])); neck = cone(q, (0, .020, -.090), (0, .098, -.078), .050, .036); head = egg(p, (0, .303, -.118), np.array([.036, .037, .047]))
        return smin(smin(smin(body, neck, .06), head, .035), cone(q, (0, .004, .12), (0, .006, .23), .034, .014), .05)
    sculpt(m, f, (-.09, .06, -.20), (.09, .36, .26), .0095, '#f6f3ea', CLOTH)
    def wing(p):               # folded: a grey shield down each side, crossing over the tail
        q = lean(p); q = np.stack([np.abs(q[:, 0]), q[:, 1], q[:, 2]], 1); return smin(egg(q, (.044, .016, .020), np.array([.034, .050, .135])), cone(q, (.040, .022, .10), (.012, .014, .285), .026, .007), .04)
    def coat(p, n):
        q = lean(p); g = rgb('#aeb8bd') * (.90 + .10 * np.sign(np.sin(q[:, 2:3] * 150 + q[:, 1:2] * 60))); g = np.where(q[:, 2:3] > .055 + .35 * np.abs(q[:, 1:2] - .02), rgb('#a3adb3'), g); g = np.where(q[:, 2:3] > .150, rgb('#2f3438'), g); return np.where((q[:, 2:3] > .150) & (np.abs(np.sin(q[:, 2:3] * 62)) > .985), rgb('#f6f3ea'), g)
    sculpt(m, wing, (-.10, .05, -.16), (.10, .28, .32), .0095, coat, CLOTH)
    m.tube([(0, .303, -.156), (0, .301, -.186), (0, .295, -.212), (0, .283, -.222)], [.0130, .0105, .0080, .0025], '#e5a634', PLAIN, 8); m.ball(.0034, '#c33a24', PLAIN, (0, .288, -.206), 1, 7, 5)
    for s in (-1, 1):
        m.ball(.0064, '#e8c858', PLAIN, (s * .0305, .315, -.136), 1, 9, 6); m.ball(.0042, '#1c1a18', PLAIN, (s * .0350, .316, -.1375), 1, 8, 5)
        sweep(m, [(s * .028, .125, .030), (s * .030, .060, .022), (s * .031, .006, .008)], [.0072, .0046, .0052], '#dba08a', seg=7)
        T = [(s * .031 + math.sin(a) * .046, .004, .010 - math.cos(a) * .050) for a in (-.52, 0, .52)]; F = np.array([(s * .031, .007, .012)])
        for t in T: sweep(m, [(s * .031, .006, .010), t], [.0046, .0026], '#dba08a', seg=5)
        for a, b in zip(T, T[1:]): m.tris([[(s * .031, .0055, .010), b, a], [(s * .031, .0050, .010), a, b]], [[(0, 1, 0)] * 3, [(0, -1, 0)] * 3], '#cf917c', PLAIN)
@part
def fish(m):                   # a perch
    Z = np.array([-.118, -.112, -.098, -.075, -.045, -.005, .035, .070, .098, .118, .128]); TOP = np.array([.000, .008, .017, .028, .041, .046, .038, .023, .014, .0125, .0150]); BOT = np.array([.004, .010, .017, .026, .034, .037, .030, .018, .011, .0115, .0145]); WID = np.array([.002, .0065, .0115, .0165, .0205, .0215, .0175, .0110, .0060, .0030, .0014])
    def body(u, v):
        z = np.interp(v, np.linspace(0, 1, 11), Z); q = u * 2 * math.pi; at = lambda A: np.interp(v * 40, np.arange(41), np.convolve(np.pad(np.interp(np.linspace(0, 1, 41), np.linspace(0, 1, 11), A), 2, 'edge'), np.ones(5) / 5, 'valid')); y = np.where(np.sin(q) > 0, at(TOP), at(BOT)) * np.sin(q); w = at(WID); gill = np.exp(-((z + .058 + .010 * np.cos(q * 2)) / .0035) ** 2) * (np.abs(np.sin(q)) < .92)
        return np.stack([w * np.sign(np.cos(q)) * np.abs(np.cos(q)) ** .85 * (1 - .085 * gill), y - .004, z], -1)
    def skin(V):
        x, y, z = V[..., 0], V[..., 1] + .004, V[..., 2]; h = np.clip(y / .042, -1, 1); c = mix_(rgb('#a9a45c'), rgb('#4e6136'), np.clip(h * 1.3 + .15, 0, 1)); c = mix_(c, rgb('#ece3c4'), np.clip(-h * 2.2 - .35, 0, 1)); bars = np.clip(1.6 * np.sin(z * 205 + .9 + 1.2 * h) - .55, 0, 1) * np.clip(h * 1.6 + .75, 0, 1) * (z > -.050) * (z < .10); c = mix_(c, rgb('#26331f'), bars * .82)
        sc = .5 + .5 * np.sin(z * 900) * np.sin(y * 900 + np.sign(np.sin(z * 450)) * 1.57); c = c * (.80 + .34 * sc * (z > -.052) + .20 * (z <= -.052))[..., None]; gill = np.exp(-((z + .058) / .003) ** 2) * (np.abs(h) < .75); c = c * (1 - .55 * gill)[..., None]; mouth = (z < -.103) * np.exp(-((y - .003 - (z + .118) * .15) / .0014) ** 2); return c * (1 - .75 * mouth)[..., None]
    m.grid(body, 32, 64, skin, METAL, solid=False)
    def fin(root, edge, c, n=9, bow=0.0, tip=None):             # rays, with the web between them drawn in at the edge
        A, B = np.array(root, float), np.array(edge, float); at = lambda Q, u: np.stack([np.interp(u, np.linspace(0, 1, len(Q)), Q[:, k]) for k in range(3)], -1)
        def f(u, v): ray = .5 + .5 * np.cos(u * n * 2 * math.pi); a, b = at(A, u), at(B, u); return a + (b - a) * (v * (1 - .16 * (1 - ray) * v))[..., None] + np.stack([.0011 * ray * (1 - v) + bow * v * v, 0 * u, 0 * u], -1)
        lo, hi = rgb(c), rgb(tip or c); m.grid(f, n * 4, 4, lo, CLOTH, True, solid=False)
        for k in range(n + 1):
            u = np.array([k / n]); a, b = at(A, u)[0], at(B, u)[0]; m.tube([a, a + (b - a) * .55 + (bow * .3, 0, 0), a + (b - a) * 1.0 + (bow, 0, 0)], [.0010, .0007, .0003], lo * .62, CLOTH, 4, solid=False)
    fin([(0, .034, -.046), (0, .040, -.020), (0, .036, .012)], [(0, .052, -.044), (0, .084, -.020), (0, .050, .026)], '#7d8656', 9); fin([(0, .034, .018), (0, .026, .042), (0, .017, .066)], [(0, .056, .034), (0, .050, .060), (0, .028, .082)], '#8c9560', 7)
    fin([(0, .009, .121), (0, -.004, .126), (0, -.017, .121)], [(0, .048, .184), (0, -.004, .160), (0, -.056, .184)], '#c9582a', 10); fin([(0, -.032, .030), (0, -.020, .062)], [(0, -.066, .056), (0, -.040, .082)], '#cf5d2b', 5)
    for s in (-1, 1):
        fin([(s * .012, -.032, -.034), (s * .009, -.035, -.020)], [(s * .018, -.056, -.012), (s * .010, -.046, .006)], '#cf5d2b', 4, s * .004); fin([(s * .0185, -.008, -.048), (s * .0190, -.022, -.048)], [(s * .030, -.012, -.006), (s * .031, -.034, -.014)], '#c98a4a', 6, s * .004)
        m.ball(.0072, '#d9a63a', METAL, (s * .0098, .0080, -.0850), 1, 14, 9, solid=False); m.ball(.0043, '#0c0d0f', METAL, (s * .0140, .0082, -.0855), 1, 12, 7, solid=False); m.ball(.0012, '#f4f1e6', PLAIN, (s * .0176, .0104, -.0868), 1, 6, 4, solid=False)

@part
def sally(m):                  # where you take hold of the bell rope: a grip of wool, and a tail with a knot in it
    y = np.linspace(-.92, .40, 23); m.tube([(.010 * math.sin(q * 5), q, .008 * math.cos(q * 4)) for q in y], .013, '#a98f62', pr.LAID, 12, solid=False)
    for i in range(9):
        a = -.27 + i * .06; e = .8 + .2 * math.sin((i + .5) / 9 * math.pi); w = lambda q: (.010 * math.sin(q * 5), q, .008 * math.cos(q * 4))
        m.tube([w(a - .002), w(a + .008), w(a + .030), w(a + .052), w(a + .062)], [.018 * e, .027 * e, .030 * e, .027 * e, .018 * e], ['#a8433a', '#efe2c4', '#3f6f86'][i % 3], CLOTH, 16, solid=False)
    m.ball(.030, '#a08a62', pr.LAID, (.0, -.86, 0), 1.2, 14, 9)
@part
def line(m): m.tube([(0, y, 0) for y in np.linspace(-.5, .5, 9)], .016, '#a98f62', pr.LAID, 14, solid=False)          # a metre of rope; game/boat.gd stretches it, and says how many turns that makes

@part
def cork(m):                   # a net float on the ferry rope, z along it: rounds of cork on a whipped sleeve, one painted
    rng = np.random.default_rng(12)
    for i, (z, r) in enumerate(((-.048, .062), (-.017, .073), (.017, .075), (.048, .063))):
        c = rgb('#b0543f') * .9 if i == 1 else rgb(('#a9794c', '#b58454', '#a37246', '#ae7d4e')[i]) * rng.uniform(.92, 1.06); j = len(m.P)
        with m.at((0, 0, z), pitch=90): m.lathe([(.020, -.0145), (r - .007, -.0145), (r, -.006), (r, .007), (r - .008, .0145), (.020, .0145)], '#ffffff', PLAIN, 15, solid=False)
        for k in range(j, len(m.P)):
            q = m.P[k]; pit = noise(q * 210 + i * 7); m.C[k] = c * (.94 + .16 * noise(q * 55 + i))[..., None] * np.where(pit > .66, .55, 1)[..., None]
    for z in (-.075, .075):
        with m.at((0, 0, z), pitch=90): m.lathe([(.016, -.012), (.026, -.004), (.026, .004), (.016, .012)], '#8d7a58', CLOTH, 9, solid=False)

@part
def paperboat(m):              # a floating lantern, for the last night
    for z in (-.066, 0, .066): m.box((.21, .020, .062), WOODL, WOOD, .005, pos=(0, .010, z), fine=True, solid=False)
    for x in (-.07, .07): m.box((.026, .014, .19), WOODC, WOOD, .003, pos=(x, -.006, 0), fine=True, solid=False)
    m.lathe([(0, .02), (.024, .02), (.024, .026), (.016, .028), (.016, .075), (.012, .078), (0, .078)], '#f0e2bd', PLAIN, 12, solid=False)
    H, a, b = .205, .076, .061
    for k in range(4):
        with m.at(yaw=k * 90):
            f = lambda u, v: np.stack([(u - .5) * 2 * (a + (b - a) * v), .024 + v * (H - .024), a + (b - a) * v - .004 * np.sin(u * math.pi) * np.sin(v * math.pi)], -1)
            glow = lambda V: rgb('#ffb867') * (1.02 * np.exp(-(((V[..., 1] - .085) / .085) ** 2 + (V[..., 0] / .075) ** 2)) + .16)[..., None]
            m.grid(f, 12, 16, glow, GLOW, True, solid=False)          # seen from above, so the far walls show their insides
            ink = [[(-.036, .078), (.036, .078), (.026, .064)], [(-.036, .078), (.026, .064), (-.026, .064)], [(-.002, .084), (-.002, .140), (-.030, .084)], [(.003, .084), (.026, .084), (.003, .128)], [(-.044, .054), (.044, .054), (.044, .0510)], [(-.044, .054), (.044, .0510), (-.044, .0510)]]       # a boat, brushed on
            m.tris([[(x, y, a + (b - a) * (y - .024) / (H - .024) + .0006) for x, y in t] for t in ink], [[(0, 0, 1)] * 3] * 6, rgb('#8a4a24') * .55, GLOW, 0.0, False)
            m.tube([(a, .016, a), (b, H + .012, b)], .0042, WOODC, WOOD, 6, solid=False); m.tube([(-b - .008, H, b), (b + .008, H, b)], .0034, WOODC, WOOD, 6, solid=False); m.tube([(-a, .026, a), (a, .026, a)], .0034, WOODC, WOOD, 6, solid=False)


@part
def paperboat_far(m):          # the same from thirty metres
    m.box((.21, .026, .19), WOODL, WOOD, 0, pos=(0, .008, 0), solid=False); H, a, b = .205, .076, .061
    for k in range(4):
        with m.at(yaw=k * 90):
            m.grid(lambda u, v: np.stack([(u - .5) * 2 * (a + (b - a) * v), .024 + v * (H - .024), a + (b - a) * v], -1), 4, 4, lambda V: rgb('#ffb867') * (1.02 * np.exp(-(((V[..., 1] - .085) / .085) ** 2 + (V[..., 0] / .075) ** 2)) + .16)[..., None], GLOW, True, solid=False)
            m.tube([(a, .016, a), (b, H + .012, b)], .0042, WOODC, WOOD, 3, solid=False)


def one(n):
    m = Mesh()
    if n in FINE: turn = m.lathe; m.lathe = lambda prof, color, kind=PLAIN, seg=12, **q: turn(prof, color, kind, max(seg, 26), **q)
    PARTS[n](m); P, N, C, K, S, G = m.soup(); sc = Scene(P, C); sc.off = .0012 if n in FINE else .012; d = finish(m, sc, .02 if n in FINE and n not in ('glove', 'flame') else 9.0, 64, 2e-5, step=.004 if n in FINE else .03)          # light is kept at the corners, so nothing you hold may have long faces
    d['bounce'] = np.full(len(d['bounce']), .10); d['col'] = np.concatenate(m.col).reshape(-1, 3) if n == 'boat' and m.col else np.zeros((0, 3))
    if n != 'boat': del d['col']
    if n == 'glove': d['bones'] = sculpted.weights(d['p'])
    return n, d

if __name__ == '__main__':
    only = sys.argv[2:] or list(PARTS)
    with Pool(4) as pool: res = dict(pool.map(one, only, chunksize=1))
    q = np.arange(90) + .5; a, y = q * math.pi * (3 - math.sqrt(5)), 1 - 2 * q / 90; r = np.sqrt(1 - y * y); D = np.stack([r * np.cos(a), y, r * np.sin(a)], 1)          # the outermost points each way: what a thing rolls and rests on
    hulls = {n: np.unique(res[n]['p'][(res[n]['p'] @ D.T).argmax(0)].round(4), axis=0).tolist() for n in SOLID if n in res}
    write(sys.argv[1], res, dict(glove=sculpted.binds(), hulls=hulls)); print(len(res), 'parts', sum(len(d['i']) for d in res.values()), 'tris')
