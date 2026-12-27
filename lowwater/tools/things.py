"""Everything that moves: the boat, the gun, the hands, the Herons and what people
asked for. Each part is its own mesh with its origin where it turns or is held.
Forward is -z. Usage: cd tools && python3 things.py ../build/things.bin"""
import sys, math
import numpy as np
from multiprocessing import Pool
from kit import *
from town import hull
import props as pr
import church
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
def cartridge_box(m):          # a leather pouch on the belt, or the same thing left lying: moulded wet over a block, bound at the mouth, and let down into it a piece of beech with fifteen holes, for the game to stand rounds in
    LC, EDGE = rgb('#7d4a2a'), '#4a2814'; H = np.array([.0655, .0455]); q = np.linspace(0, math.pi / 2, 7); D = np.concatenate([np.stack([np.cos(q + k * math.pi / 2), np.sin(q + k * math.pi / 2)], 1) for k in range(4)]); S = np.repeat([(1, 1), (-1, 1), (-1, -1), (1, -1)], 7, axis=0).astype(float)
    i = np.concatenate([np.r_[np.arange(k * 7, k * 7 + 6), k * 7 + 6 + np.linspace(0, 1, n + 1)[:-1]] for k, n in enumerate((8, 5, 8, 5))] + [[28]]); wrap = lambda A: np.stack([np.interp(i, np.arange(29), np.r_[A[:, c], A[0, c]]) for c in (0, 1)], 1); D, S = wrap(D), wrap(S)
    def ring(o, y, r=.0135, k=1.0):                              # its outline, drawn in by o; the leather bellies between the corners
        b = .0020 * math.sin(np.clip((y + .004) / .052, 0, 1) * math.pi) * k; P = S * (H - r) + D * (r - o); P = P + np.column_stack([np.sign(S[:, 0]) * (np.abs(S[:, 0]) > .999) * np.clip(1 - S[:, 1] ** 2, 0, 1) * .7 * b, np.sign(S[:, 1]) * (np.abs(S[:, 1]) > .999) * np.clip(1 - S[:, 0] ** 2, 0, 1) * b]); return np.column_stack([P[:, 0], np.full(len(P), y), P[:, 1]])
    a = np.linspace(0, math.pi / 2, 6); rows = [ring(0, y) for y in np.linspace(.0490, .0055, 7)] + [ring(.0115 * (1 - math.cos(q)), .0055 - .0115 * math.sin(q)) for q in a[1:]]; low = rows[-1]; rows += [low * (s, 1, s) + (0, -.0003 * (1 - s), 0) for s in (.6, .2, .0)]; V = np.stack(rows, 1); m.grid(lambda u, v: V, V.shape[0] - 1, V.shape[1] - 1, lambda V: LC * (.80 + .40 * fbm(V * 34, 3) - .22 * np.exp(-((V[..., 1] - .0425) / .004) ** 2) - .20 * np.clip((.004 - V[..., 1]) / .010, 0, 1))[..., None], CLOTH, solid=True)
    Q = ring(.0024, .0490, k=0); Q = np.concatenate([Q[10:-1], Q[:11]]); m.tube(Q, .0034, EDGE, CLOTH, 9, solid=False); R = ring(-.0004, .0415); sewn(m, R[::-1], np.column_stack([D[:, 0], D[:, 0] * 0, D[:, 1]])[::-1], .0062, .0010)
    y = np.r_[np.linspace(.0445, .0055, 7), .0055 - .0115 * np.sin(a[1:])]; o = np.r_[np.zeros(7), .0115 * (1 - np.cos(a[1:]))]; X = H[0] - o + .0008 * np.sin(np.clip((y + .004) / .052, 0, 1) * math.pi); P = np.concatenate([np.stack([X, y, y * 0 + .024], 1), np.stack([-X, y, y * 0 + .024], 1)[::-1]]); m.tube(P, .0021, EDGE, CLOTH, 7, solid=False)          # the seam: front and sides are one piece, and the back is let in
    N = np.concatenate([np.stack([np.r_[np.ones(7), np.cos(a[1:])], -np.r_[np.zeros(7), np.sin(a[1:])], y * 0], 1)] * 2); N[12:] = N[12:][::-1] * (-1, 1, 1); sewn(m, P + N * .0003 - [0, 0, .0052], N, .0062, .0010)
    # the block
    top, hole = .0505, .0065; cx, cz = -.046 + np.arange(5) * .023, -.025 + np.arange(3) * .025; W = lambda V: rgb('#a4713f') * (.86 + .25 * noise(V * (60, 60, 60)))[..., None]
    ex, ez = np.r_[-.0615, (cx[1:] + cx[:-1]) / 2, .0615], np.r_[-.0415, (cz[1:] + cz[:-1]) / 2, .0415]
    for i in range(5):
        for j in range(3):
            c = np.array([cx[i], cz[j]]); x0, x1, z0, z1 = ex[i] - c[0], ex[i + 1] - c[0], ez[j] - c[1], ez[j + 1] - c[1]; q = np.unique(np.r_[np.linspace(0, pr.TAU, 21)[:-1], [math.atan2(z, x) % pr.TAU for x in (x0, x1) for z in (z0, z1)]]); q = np.r_[q, q[0] + pr.TAU]; d = np.stack([np.cos(q), np.sin(q)], 1)
            t = np.minimum(np.where(d[:, 0] > 0, x1, x0) / np.where(np.abs(d[:, 0]) < 1e-9, 1e-9 * np.where(d[:, 0] > 0, 1, -1), d[:, 0]), np.where(d[:, 1] > 0, z1, z0) / np.where(np.abs(d[:, 1]) < 1e-9, 1e-9 * np.where(d[:, 1] > 0, 1, -1), d[:, 1])); L3 = lambda r, y: np.column_stack([c[0] + d[:, 0] * r, np.full(len(d), y), c[1] + d[:, 1] * r])
            Q = [(L3(t, top), 1.0, 1), (L3(hole + .0008, top), .92, 1), (L3(hole, top - .0009), .60, 0), (L3(hole, top - .013), .10, 0)]; n_in = np.column_stack([-d[:, 0], d[:, 0] * 0, -d[:, 1]]); up = np.tile((0., 1., 0.), (len(d), 1))
            for (A, ka, fa), (B, kb, fb) in zip(Q, Q[1:]):
                F, G_ = (up, up) if fa and fb else (norm(up + n_in),) * 2 if fa else (n_in, n_in); T = np.concatenate([np.stack([A[:-1], B[1:], B[:-1]], 1), np.stack([A[:-1], A[1:], B[1:]], 1)]); M = np.concatenate([np.stack([F[:-1], G_[1:], G_[:-1]], 1), np.stack([F[:-1], F[1:], G_[1:]], 1)]); K = np.concatenate([np.tile((ka, kb, kb), (len(d) - 1, 1)), np.tile((ka, ka, kb), (len(d) - 1, 1))]); f = (np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]) * M[:, 0]).sum(1) < 0; T[f], M[f], K[f] = T[f][:, ::-1], M[f][:, ::-1], K[f][:, ::-1]
                keep = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) > 1e-10; T, M, K = T[keep], M[keep], K[keep]; m.tris(T, M, W(T) * K[..., None], WOOD, grain=(T[..., 0], T[..., 2] + T[..., 1]), solid=False)
            with m.at((c[0], top - .012, c[1])): m.lathe([(hole + .0004, 0), (0, .0001)], '#120b06', PLAIN, 12, solid=False)
    # behind, two loops for the belt; in front a stud, for a lid it lost long ago
    for x in (-.034, .034):
        y = np.linspace(.0030, .0420, 11); z = .0472 + .0032 * np.sin(np.clip((y - .008) / .029, 0, 1) * math.pi) ** .6; ribbon(m, np.stack([y * 0 + x, y, z], 1), .0160, .0026, '#5c351d', CLOTH); [m.ball(.0030, BRASS, METAL, (x + e, y_, .0485), .5, 10, 5) for y_ in (.0058, .0392) for e in (-.0042, .0042)]
    with m.at((0, .0275, -.0470), pitch=-90): m.lathe([(.0070, 0), (.0066, .0010), (.0042, .0014), (.0030, .0022), (.0033, .0034), (.0046, .0043), (.0043, .0055), (.0026, .0062), (0, .0064)], BRASS, METAL, 18, solid=False)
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
def sewn(m, path, n, every=.0072, w=.0011, fill=.64, color='#e4d2ac'):          # waxed thread on leather, each stitch a little roof: path, and which way is out (one for all, or one a point)
    path = np.asarray(path, float); L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(path, axis=0), axis=1))]; n = np.broadcast_to(np.asarray(n, float), path.shape); at = lambda X, s: np.stack([np.interp(s, L, X[:, i]) for i in range(3)], -1)
    s = np.arange(every * .3, L[-1] - every * fill, every); a, b, k = at(path, s), at(path, s + every * fill), norm(at(n, s + every * fill / 2)); d = norm(b - a); e = np.cross(d, k) * w / 2; up = k * w * .55; a2, b2 = a + d * w * .5 + up, b - d * w * .5 + up; P, N = [], []
    for q in (1, -1):
        for t in ((a, b, b2), (a, b2, a2)): t = [t[0] + e * q * (.4 if t[0] is a else 0), t[1] + e * q * .4 if t[1] is b else t[1], t[2]]; P.append(np.stack(t, 1)); N.append(np.repeat(norm(k + e * q / w * 1.6)[:, None], 3, 1))
    P, N = np.concatenate(P), np.concatenate(N); f = (np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]) * N[:, 0]).sum(1) < 0; P[f] = P[f][:, ::-1]; m.tris(P, N, color, CLOTH, solid=False)
@part
def satchel(m):                # on the left hip; origin at the middle of its open mouth. Two panels and a gusset, piped where they meet; bound round the mouth; and outside it a pocket whose flap buckles down
    LC, EDGE, L = rgb('#8a5a34'), '#5c351d', .150; hide = lambda V, k=1.0: LC * k * (.66 + .62 * fbm(V * (26, 20, 26) + 4, 3))[..., None]
    hx = lambda y: .0455 + .0050 * np.sin(np.clip(-np.asarray(y) / .25, 0, 1) * 2.6) - .0070 * np.clip((-np.asarray(y) - .19) / .06, 0, 1) ** 2          # how far each panel stands from the middle
    a = np.linspace(0, math.pi / 2, 9); R = .048; O = np.concatenate([np.column_stack([np.full(9, -L), np.linspace(0, -.252 + R, 10)[:-1]]), np.column_stack([-L + R - R * np.cos(a), -.252 + R - R * np.sin(a)]), np.column_stack([np.linspace(-L + R, L - R, 12)[1:-1], np.full(10, -.252)])]); O = np.concatenate([O, (O * (-1, 1))[:19][::-1]])          # its outline, along and up
    O[:, 1] -= .004 * np.cos(O[:, 0] / L * math.pi / 2) * (O[:, 1] < -.20); half = lambda y: np.interp(-y, -O[:19, 1], -O[:19, 0])
    t_ = np.r_[np.linspace(0, .204, 14), .204 + .0518 * np.sin(np.linspace(0, 1, 10)[1:] * math.pi / 2)]; row = lambda v: -np.interp(v, np.linspace(0, 1, 23), t_)
    def face(z, y, out=0.0): w = np.maximum(half(y), .02); q = np.clip(1 - (z / w) ** 2, 0, 1); t = np.clip(-y / .256, 0, 1); return hx(y) + out + .0105 * np.sin(t * math.pi) ** .8 * q ** .6 + .0022 * (fbm(np.stack([z * 16, y * 16, y * 0], -1), 2) - .5) * q ** .5
    for s in (-1, 1):
        f = lambda u, v, s=s: (lambda y: (lambda z: np.stack([s * face(z, y), y, z], -1))(s * (u - .5) * 2 * half(y)))(row(v)); m.grid(f, 22, 22, lambda V: hide(V) * (1 - .30 * np.clip((-V[..., 1] - .21) / .05, 0, 1))[..., None], CLOTH)
        f = lambda u, v, s=s: (lambda y: np.stack([s * (face((u - .5) * 2 * L, y) - .0016 - .0026 * np.clip(v * 6, 0, 1)), y, -s * (u - .5) * 2 * (L - .0042)], -1))(-.128 * v); m.grid(f, 14, 8, lambda V: rgb('#6b5136') * (.30 + .75 * np.clip(1 + V[..., 1] / .11, 0, 1) ** 1.6)[..., None] * (.8 + .4 * noise(V * 90))[..., None], CLOTH)          # lined with canvas
        P = np.column_stack([s * (hx(O[:, 1]) + .0004), O[:, 1], O[:, 0]]); m.tube(P, .0027, EDGE, CLOTH, 7)
        f = lambda u, v, s=s: np.stack([-s * (u - .5) * 2 * (hx(-.128 * v) + .0006), -.128 * v, s * -(L - .0066) + 0 * u], -1); m.grid(f, 4, 8, lambda V: rgb('#6b5136') * (.26 + .66 * np.clip(1 + V[..., 1] / .11, 0, 1) ** 1.6)[..., None], CLOTH)
    m.grid(lambda u, v: np.stack([(v - .5) * .092, u * 0 - .124 + .004 * np.cos(u * 9), (u - .5) * .286], -1), 10, 4, '#2a1c10', CLOTH)
    s_ = np.linspace(0, 1, len(O)); d = np.gradient(O, axis=0); d = norm(np.column_stack([d[:, 1], -d[:, 0]]))
    def g_(u, v): z, y, a, b = (np.interp(u, s_, q) for q in (*O.T, *d.T)); k = .0055 * np.sin(np.clip(v, 0, 1) * math.pi) ** .7 * np.clip(-y / .03, 0, 1); return np.stack([(.5 - v) * 2 * hx(y), y - b * k, z - a * k], -1)
    m.grid(g_, 54, 8, lambda V: hide(V, .82) * (1 - .22 * np.exp(-(V[..., 0] / .006) ** 2))[..., None], CLOTH)
    i = np.array(rounded([(-.0458, -.1440), (-.0400, -.1500), (.0400, -.1500), (.0458, -.1440), (.0458, .1440), (.0400, .1500), (-.0400, .1500), (-.0458, .1440)], 4)); i = np.concatenate([i, i[:1]]); m.tube(np.stack([i[:, 0], np.full(len(i), .0008), i[:, 1]], 1), .0043, EDGE, CLOTH, 9)          # the binding
    z = np.linspace(-.135, .135, 30); sewn(m, np.column_stack([-face(z, z * 0 - .0085) - .0003, z * 0 - .0085, z]), (-1, 0, 0))
    j = slice(9, -9); q = O[j] * (.957, 1) + (0, .0065); sewn(m, np.column_stack([-face(q[:, 0], q[:, 1]) - .0003, q[:, 1], q[:, 0]]), (-1, 0, 0))
    # the pocket, blocked over a last so that it stands out, and its flap
    ph = lambda y: .116 - .012 * np.clip((-y - .188) / .026, 0, 1) ** 2.2; dep = lambda z, y: .0150 * (np.clip((ph(y) - np.abs(z)) / .014, 0, 1) * np.clip((y + .214) / .014, 0, 1)) ** .45; pk = lambda z, y: -face(z, y) - dep(z, y) - .0006
    v_ = np.r_[np.linspace(.040, .199, 7), .199 + .015 * np.sin(np.linspace(0, 1, 7)[1:] * math.pi / 2)]; e = np.r_[-1, -.985, -.955, -.92, -.88, np.linspace(-.80, .80, 9), .88, .92, .955, .985, 1]
    m.grid(lambda u, v: (lambda y, k: (lambda z: np.stack([pk(z, y), y, z], -1))(-k * ph(y)))(-np.interp(v, np.linspace(0, 1, 13), v_), np.interp(u, np.linspace(0, 1, 19), e)), 18, 12, lambda V: hide(V, .94), CLOTH)
    y = np.r_[np.linspace(-.150, -.200, 5)]; q = np.concatenate([np.column_stack([-ph(y) - .0035, y]), np.column_stack([np.linspace(-.100, .100, 21), np.full(21, -.2168)]), np.column_stack([ph(y) + .0035, y])[::-1]]); sewn(m, np.column_stack([-face(q[:, 0], q[:, 1]) - .0004, q[:, 1], q[:, 0]]), (-1, 0, 0))
    fw = lambda t: .1235 - .034 * np.clip((t - .80) / .20, 0, 1) ** 2.4; fy = lambda t, k: -.0165 - (.158 - .010 * np.abs(k) ** 2.5) * t
    def flap(k, t, out=0.0): z, y = k * fw(t), fy(t, k); base = np.minimum(pk(np.clip(z, -.100, .100), np.clip(y, -.195, -.040)), -face(z, y)); x = -face(z, y) - .0022 + (base + face(z, y)) * np.clip((t - .02) / .16, 0, 1) ** .8 - .0022 * t - .0016 * np.sin(k * 5 + 1) * t ** 2; return np.stack([x - out, y, z], -1)
    m.grid(lambda u, v: flap(1 - 2 * u, v), 22, 18, lambda V: hide(V, 1.10) * (1 - .12 * np.exp(-((V[..., 1] + .036) / .008) ** 2))[..., None], CLOTH); m.grid(lambda u, v: flap(2 * u - 1, v, -.0010), 12, 8, '#7a5a3c', CLOTH)
    t = np.linspace(0, 1, 26); k = np.linspace(-1, 1, 26); m.tube(np.concatenate([flap(k * 0 - 1, t, -.0009), flap(k, k * 0 + 1, -.0009)[1:], flap(k * 0 + 1, t[::-1], -.0009)[1:]]), .0021, EDGE, CLOTH, 7); m.tube(flap(k, k * 0 + .004, -.0010), .0021, EDGE, CLOTH, 6)
    sewn(m, np.concatenate([flap(t[1:24] * 0 - .955, t[1:24], .0003), flap(k * .955, k * 0 + .955, .0003)[1:-1], flap(t[1:24] * 0 + .955, t[1:24][::-1], .0003)]), (-1, 0, 0)); sewn(m, flap(k * .97, k * 0 + .055, .0003), (-1, 0, 0))
    for zc in (-.070, .070):                                   # two straps: sewn down, through a buckle, under a keeper
        kk = zc / .1235; t = np.linspace(.13, .90, 13); S = flap(t * 0 + kk, t, .0014); S[:, 2] = zc; by = -.1830; bx = pk(np.array(zc), np.array(by)) - .0052; tail = np.array([(S[-1, 0] - .0004, -.1690, zc), (bx - .0010, -.1765, zc), (bx - .0014, by, zc), (bx - .0002, -.1900, zc), (bx + .0010, -.2000, zc), (bx - .0010, -.2125, zc), (bx - .0048, -.2230, zc + .0012)]); P = np.concatenate([S, pr.curve(tail, 3)]); w = np.full(len(P), .0190); w[-3:] = (.0180, .0150, .0085); ribbon(m, P, w, .0026, CUFF, CLOTH, (0, 0, 1))
        for z in (-.0072, .0072): sewn(m, S[:5] + (-.0014, 0, z), (-1, 0, 0), .0066, .0010)
        sewn(m, [S[4] + (-.0014, 0, -.0072), S[4] + (-.0014, 0, .0072)], (-1, 0, 0), .0048, .0010); m.ball(.0030, BRASS, METAL, tuple(S[0] + (-.0014, -.0060, 0)), .5, 12, 5)
        ribbon(m, [(pk(np.array(zc), np.array(y)) - d, y, zc) for y, d in ((-.2085, .0012), (-.2010, .0016), (-.1935, .0024), (-.1865, .0036))], .0170, .0020, EDGE, CLOTH, (0, 0, 1))          # what holds the buckle
        q = np.array(rounded([(-.0105, -.0128), (.0105, -.0128), (.0125, -.0108), (.0125, .0108), (.0105, .0128), (-.0105, .0128), (-.0125, .0108), (-.0125, -.0108)], 3)); q = np.concatenate([q, q[:1]]); m.tube(np.column_stack([bx + .0010 - .10 * (q[:, 0] - .002) ** 2 * 100 * .1, by + q[:, 0], zc + q[:, 1]]), .0019, BRASS, METAL, 9)
        m.tube([(bx + .0012, by, zc - .0118), (bx + .0012, by, zc + .0118)], .0015, BRASS, METAL, 8); m.tube([(bx - .0012, by, zc), (bx - .0036, by + .0030, zc), (bx - .0034, by + .0120, zc)], [.0014, .0013, .0009], BRASS, METAL, 8)
        x_ = bx - .0010; ribbon(m, [(x_ + .0052, -.2000, zc - .0100), (x_ + .0006, -.2000, zc - .0112), (x_ - .0012, -.2000, zc - .0092), (x_ - .0016, -.2000, zc), (x_ - .0012, -.2000, zc + .0092), (x_ + .0006, -.2000, zc + .0112), (x_ + .0052, -.2000, zc + .0100)], .0072, .0018, EDGE, CLOTH, (0, 1, 0))
        for c in (S[-1], P[-7], P[-4]): m.ball(.0016, '#170d07', PLAIN, tuple(c + (-.0014, 0, 0)), .4, 8, 4)
    for z in (-.075, .075):                                    # two loops, riveted, that the belt goes through
        ribbon(m, pr.curve([(.0520, -.060, z), (.0535, -.040, z), (.0560, -.020, z), (.0585, .012, z), (.0535, .036, z), (.0420, .0435, z), (.0330, .034, z), (.0385, .012, z), (.0415, -.010, z), (.0420, -.024, z)], 3), .030, .0032, '#69391f', CLOTH, (0, 0, 1)); [m.ball(.0036, BRASS, METAL, (.0568, y, z + w), .5, 10, 5) for y, w in ((-.050, -.008), (-.050, .008))]
# ---- what people asked for ----
def tinround(m, w, d, prof, c, r=.014, n=6, fill=(0, 0), kind=METAL, crease=40):          # pressed tin round a box with round corners: prof is (how far in, how high[, corner]), from the bottom up
    V = [pr.rrect(w - 2 * i, d - 2 * i, q[0] if q else max(r - i, .0012), y, n) @ np.array([(1, 0, 0), (0, 0, -1), (0, 1, 0)]) for i, y, *q in prof]; pr.skin(m, [V[0] * (0, 1, 0)] * fill[0] + V + [V[-1] * (0, 1, 0)] * fill[1], c, kind, crease)
def printed(m, j, w, d, r=.014):                               # what was drawn flat since j goes round the side of such a box, its middle at the middle of the front
    a, b, q = w / 2 - r, d / 2 - r, r * math.pi / 2
    for i in range(j, len(m.P)):
        P = pr.local(m, i); x = P[..., 0]; s, x = np.where(x < 0, -1, 1), np.abs(x); g = np.clip((x - a) / r, 0, math.pi / 2); over = np.maximum(x - a - q, 0); o = r + P[..., 2]
        R, t = m.stack[-1]; m.P[i] = np.stack([s * (np.minimum(x, a) + o * np.sin(g)), P[..., 1], b + o * np.cos(g) - over], -1) @ R.T + t; m.N[i] = norm(np.stack([s * np.sin(g), g * 0, np.cos(g)], -1) @ R.T)
pr.HAND.update(R=([[(.12, 1.9), (.10, 0)], [(-.05, 1.62), (.42, 1.95), (.92, 1.72), (.80, 1.18), (.16, .98)], [(.30, 1.0), (.62, .55), (.92, .05), (1.22, .12)]], 1.22), c=([[(.80, .80), (.50, 1.0), (.14, .62), (.26, .08), (.58, .02), (.92, .28)]], .86), p=([[(.10, 1), (.12, -.95)], [(.12, .60), (.42, 1), (.80, .72), (.66, .12), (.34, .02), (.12, .26)], [(.60, .06), (.84, .02), (1.0, .18)]], .98))
@part
def tin(m):                    # recipe tin, held round the middle: a pressed box with a printed lid, hinged behind and hasped in front, and her mother's label
    red, cr, dk, W, D = rgb('#c9482f'), rgb(CREAM), rgb('#8f2f22'), .170, .115; bare_ = '#7d7f7c'; g = np.random.default_rng(5)
    def worn(c, lo, k=.35): return lambda P: np.asarray(c) * (.86 + .22 * fbm(P * 22 + 3, 2))[..., None] * (1 - k * np.clip((lo + .016 - P[..., 1]) / .016, 0, 1) * fbm(P * 90, 2))[..., None]          # dulled where it stands
    tinround(m, W, D, [(.0120, -.0394), (.0105, -.0402), (.0090, -.0394), (.0040, -.0394), (.0022, -.0424), (.0002, -.0427), (-.0018, -.0420), (-.0024, -.0404), (-.0018, -.0388), (0, -.0382)], bare_, fill=(1, 0))          # the bottom is let in and rolled over the sides
    tinround(m, W, D, [(0, -.0383), (0, -.0290), (0, -.0290)][:2], worn(cr, -.040), n=6); tinround(m, W, D, [(0, -.0290), (0, -.0278)], worn(rgb(MUST) * .8, -.040)); tinround(m, W, D, [(0, -.0278), (0, -.0100), (0, .0100), (0, .0275)], worn(red, -.028))
    LW, LD, lr = .175, .120, .0165
    tinround(m, LW, LD, [(.0027, .0276), (.0006, .0262), (-.0016, .0264), (-.0027, .0280), (-.0020, .0296), (0, .0304)], cr * .9, lr); tinround(m, LW, LD, [(0, .0304), (0, .0338)], worn(cr, .02), lr); tinround(m, LW, LD, [(0, .0338), (0, .0350)], red, lr)
    tinround(m, LW, LD, [(0, .0350), (0, .0452), (.0009, .0482), (.0030, .0503), (.0062, .0512), (.0100, .0512, 0.0095), (.0114, .0506, 0.0090)], worn(cr, .02), lr); tinround(m, LW, LD, [(.0114, .0506, 0.0090), (.0124, .0500, 0.0086), (.0138, .0500, 0.0080), (.0148, .0506, 0.0076)], rgb(MUST) * .85, lr); tinround(m, LW, LD, [(.0148, .0506, 0.0076), (.0168, .0524, 0.0066), (.0200, .0532, 0.0050), (.0300, .0533, 0.0030)], worn(cr, .02), lr, fill=(0, 1))
    ink = lambda P, k=.10: (.92 + k * noise(P * 160))[..., None]
    with m.at((0, .0535, 0), pitch=-90):                      # printed on the lid: plums and their leaves, in a ring
        e = lambda a, k=1.0: np.array([.0500 * k * math.cos(a), .0275 * k * math.sin(a)]); pr.stroke(m, [e(a) for a in np.linspace(0, 6.2832, 41)], .0011, 0, lambda P: rgb('#5d4a2a') * ink(P), 2)
        def leaf(p, a, L, c):
            t = np.linspace(0, 1, 6); h = .30 * L * np.sin(math.pi * t ** .8) ** .9; u, v = np.array([math.cos(a), math.sin(a)]), np.array([-math.sin(a), math.cos(a)]); mid = p + np.outer(t * L, u) + np.outer(.10 * L * np.sin(t * 3), v)
            for s, k in ((1, 1.12), (-1, .80)):
                q = mid + s * h[:, None] * v; Z = lambda X: np.column_stack([X, np.full(len(X), .0002)]); A, B = Z(mid), Z(q); T = np.concatenate([np.stack([A[:-1], A[1:], B[1:]], 1), np.stack([A[:-1], B[1:], B[:-1]], 1)]); m.tris(T if s > 0 else T[:, ::-1], np.tile((0., 0., 1.), (len(T), 3, 1)), rgb(c) * k, METAL, solid=False)
            pr.stroke(m, [mid[0], mid[2], mid[-1]], .0006, .0004, '#2f4630', 2)
        for i in range(22):
            a = i * 6.2832 / 22 + .10; s = 1 if i % 2 else -1; T = math.atan2(.0275 * math.cos(a), -.0500 * math.sin(a)); leaf(e(a), T + s * g.uniform(.55, .95), g.uniform(.0125, .0160), g.choice(['#4d7047', '#5d7d43', '#3f6350']))
        for a in (.42, 1.57, 2.72, 3.56, 4.71, 5.86):
            for k, (dx, dy) in enumerate(((-.0042, -.0012), (.0044, .0010))):
                c = e(a) + (dx, dy); r = .0058 - .0005 * k; q = np.linspace(0, 6.2832, 21); X = np.stack([c[0] + r * np.cos(q), c[1] + r * 1.12 * np.sin(q), q * 0 + .0005 + .0002 * k], 1); hi = (*(c + (-.0016, .0020)), .0005 + .0002 * k); C0, C1 = rgb('#a77aa0'), rgb('#54305a')
                m.tris([[hi, X[i], X[i + 1]] for i in range(20)], np.tile((0., 0., 1.), (20, 3, 1)), np.array([[C0, C1, C1]] * 20), METAL, solid=False); pr.stroke(m, [c + (.0008, r * 1.0), c + (.0022, 0), c + (.0006, -r * .8)], .0006, .0009 + .0002 * k, '#371d3c', 3)
    # hinges: a leaf on the box, a leaf bent over the rolled edge of the lid, and the barrel they turn in
    for x in (-.046, .046):
        ribbon(m, [(x, y, z) for y, z in ((.0100, -.0580), (.0160, -.0580), (.0205, -.0584), (.0232, -.0602))], .024, .0009, BRASS, METAL); ribbon(m, [(x, y, z) for y, z in ((.0250, -.0634), (.0282, -.0640), (.0310, -.0628), (.0332, -.0607), (.0440, -.0606))], .024, .0009, BRASS, METAL)
        for k in range(3): m.tube([(x - .0118 + k * .0080, .0236, -.0618), (x - .0042 + k * .0080, .0236, -.0618)], .0024, BRASS, METAL, 12)
        m.tube([(x - .0130, .0236, -.0618), (x + .0132, .0236, -.0618)], .0011, bare_, METAL, 8); [m.ball(.0016, '#a87a2c', METAL, (x + s * .007, y, z), .7, 9, 5) for s in (-1, 1) for y, z in ((.0140, -.0585), (.0395, -.0611))]
    m.box((.0060, .0520, .0008), red * .8, METAL, .0002, pos=(0, -.0020, -.0577), fine=True); [m.box((.0060, .0085, .0008), cr * .8, METAL, .0002, pos=(0, -.0335, -.0577), fine=True)]          # where the sheet was joined
    # the hasp, sprung over its staple, its end curled up for a thumb
    H = pr.curve([(0, .0445, .0606), (0, .0370, .0606), (0, .0325, .0612), (0, .0295, .0640), (0, .0268, .0641), (0, .0236, .0616), (0, .0195, .0592), (0, .0140, .0588), (0, .0112, .0600), (0, .0100, .0624), (0, .0112, .0640)], 4); ribbon(m, H, np.interp(np.arange(len(H)), [0, 4, 22, 34, 40], [.0240, .0250, .0200, .0165, .0120]), .0011, BRASS, METAL)
    m.box((.0105, .0040, .0005), '#241c12', PLAIN, 0, pos=(0, .0182, .0596)); ribbon(m, [(x, .0182, z) for x, z in ((-.0038, .0590), (-.0038, .0608), (-.0024, .0624), (0, .0629), (.0024, .0624), (.0038, .0608), (.0038, .0590))], .0024, .0013, bare_, METAL, (0, 1, 0)); [m.ball(.0018, '#a87a2c', METAL, (s * .0078, .0400, .0612), .7, 10, 6) for s in (-1, 1)]
    # her label, pasted on by hand, one corner coming away
    with m.at((-.001, -.0098, .0579), roll=1.2):
        w, h = .098, .0315; lift = lambda x, y: .0055 * np.clip((x / w + y / h - .74) / .26, 0, 1) ** 1.6 + .00010 * np.sin(x * 160) * np.sin(y * 210 + 1)
        f = lambda u, v: (lambda x, y: np.stack([x + (fbm(np.stack([y * 300, y * 0, u * 3], -1), 2) - .5) * .0009 * (np.abs(u - .5) > .49), y + (fbm(np.stack([x * 300, x * 0, v * 3], -1), 2) - .5) * .0009 * (np.abs(v - .5) > .49), lift(x, y)], -1))((u - .5) * w, (v - .5) * h)
        m.grid(f, 40, 14, lambda V: rgb('#efe2c2') * (1.02 - .34 * np.clip(np.maximum(np.abs(V[..., 0] - V[..., 0].mean()) / w, np.abs(V[..., 1] - V[..., 1].mean()) / h) * 2 - .72, 0, 1) - .20 * np.clip(fbm(V * 55, 3) - .5, 0, 1))[..., None] * (1, .985, .94), PLAIN, True)
        for q, t in ((.0022, .0007), (.0036, .0003)): a, b = w / 2 - q, h / 2 - q; pr.stroke(m, [(-a, -b), (a, -b)], t, .0004, '#8f3a2c', 2); pr.stroke(m, [(-a, b), (a * .62, b)], t, .0004, '#8f3a2c', 2); pr.stroke(m, [(-a, -b), (-a, b)], t, .0004, '#8f3a2c', 2); pr.stroke(m, [(a, -b), (a, b * .22)], t, .0004, '#8f3a2c', 2)
        pr.written(m, 'Recipes', -.0370, -.0002, .0070, .00085, .0005, '#33283a', .30, .02); pr.stroke(m, [(-.034, -.0042), (-.010, -.0034), (.012, -.0038)], .0006, .0005, '#33283a', 5); pr.written(m, 'do not lend', -.0060, -.0112, .0034, .00050, .0005, '#33283a', .30, .01)
    # knocks: along the corners, where a tin meets shelves
    def knocked(x, y, q, tall, *box):
        j = len(m.P); pr.blot(m, 0, 0, q * 1.24, .0002, '#d3bd96', g, 15, 0, .34); pr.blot(m, q * .06, 0, q, .0004, '#6a665e', g, 15, 0, .42); pr.blot(m, -q * .10, -q * .25, q * .5, .0006, '#74503a', g, 9, 0, .40)
        R, t = m.stack[-1]
        for i in range(j, len(m.P)): m.P[i] = (pr.local(m, i) * (.55 if tall else 1.25, 1.35 if tall else .50, 1) + (x, y, 0)) @ R.T + t
        printed(m, j, *box)
    for x, y, q, t in ((.0800, .0170, .0040, 1), (.0830, -.0200, .0030, 1), (-.0815, -.0060, .0042, 1), (.0560, -.0365, .0034, 0), (.0842, -.0350, .0044, 1), (.1700, -.0360, .0040, 0), (-.1690, .0100, .0040, 1), (-.0840, -.0350, .0032, 1)): knocked(x, y, q, t, W, D)
    for x, y, q, t in ((-.0850, .0420, .0032, 1), (.0480, .0475, .0030, 0), (.1760, .0440, .0040, 1)): knocked(x, y, q, t, LW, LD, lr)
@part
def bell(m):                   # school hand bell, held by the handle: cast brass, a tang up through turned rosewood, and the school's name cut round the waist
    WD, OLD = '#6e3520', '#8c6420'; K = pr.curve([(.0085, .0520, 0), (.0118, .0490, 0), (.0136, .0440, 0), (.0122, .0385, 0), (.0094, .0352, 0), (.0086, .0322, 0), (.0094, .0290, 0), (.0118, .0190, 0), (.0139, .0060, 0), (.0144, -.0060, 0), (.0136, -.0210, 0), (.0116, -.0360, 0), (.0106, -.0430, 0)], 4)[:, :2]
    j = len(m.P); m.lathe([(0, .0545), (.0050, .0540), *K, (.0118, -.0440), (.0126, -.0452), (.0126, -.0474), (.0118, -.0486), (.0108, -.0492), (.0106, -.0520)], WD, WOOD, 32, solid=False)
    for i in range(j, len(m.P)): y = pr.local(m, i)[..., 1:2]; m.C[i] = m.C[i] * (1 + .55 * np.exp(-((y + .004) / .020) ** 2) + .35 * np.exp(-((y - .046) / .006) ** 2))          # paler where twenty-two years of one palm went
    m.lathe([(0, .0585), (.0030, .0583), (.0050, .0572), (.0056, .0556), (.0056, .0540), (.0050, .0532)], BRASS, METAL, 22)          # the tang, riveted over a washer
    for y in (.0330, .0305): m.lathe([(.0086, y + .0008), (.0092, y), (.0086, y - .0008)], '#3a190e', WOOD, 26)
    m.lathe([(.0108, -.0502), (.0130, -.0506), (.0136, -.0518), (.0136, -.0560), (.0130, -.0572), (.0118, -.0580), (.0118, -.0596), (.0150, -.0606), (.0168, -.0622), (.0168, -.0634), (.0150, -.0648), (.0128, -.0656), (.0124, -.0668)], BRASS, METAL, 36)
    out = pr.curve([(.0110, -.0655, 0), (.0200, -.0672, 0), (.0285, -.0720, 0), (.0338, -.0800, 0), (.0364, -.0900, 0), (.0384, -.1020, 0), (.0405, -.1140, 0), (.0436, -.1265, 0), (.0487, -.1400, 0), (.0553, -.1530, 0), (.0620, -.1636, 0), (.0662, -.1690, 0)], 4)[:, :2]; at_ = lambda y: np.interp(-np.asarray(y), -out[:, 1], out[:, 0])
    m.lathe([*out, (.0676, -.1712), (.0680, -.1728), (.0676, -.1743), (.0664, -.1750), (.0648, -.1746)], BRASS, METAL, 72)
    j = len(m.P); m.lathe([(.0648, -.1746), (.0622, -.1712), (.0580, -.1650), (.0515, -.1540), (.0450, -.1400), (.0402, -.1265), (.0372, -.1140), (.0350, -.1020), (.0328, -.0905), (.0290, -.0820), (.0210, -.0765), (0, -.0750)][::-1], '#9a7430', METAL, 56, flip=False)          # inside it was never polished
    for i in range(j, len(m.P)): y = pr.local(m, i)[..., 1:2]; m.C[i] = m.C[i] * np.interp(y, [-.172, -.160, -.120], [1.35, .80, .55])
    for y, w in ((-.0905, .0007), (-.0934, .0005), (-.1262, .0005), (-.1290, .0007), (-.1318, .0005), (-.1625, .0005), (-.1648, .0007)):          # lines turned into it, and the beads between them
        R = float(at_(y)); m.lathe([(R + .0002, y + w), (R + .00055, y + w * .5), (R + .00055, y - w * .5), (R + .0002 + w * .4, y - w)], OLD, METAL, 60)
    for h in (0, math.pi):
        j = len(m.P); pr.lettered(m, 'LONG HILL', 0, -.1152, .0108, lambda V: np.full((*V.shape[:2], 3), rgb('#5b3f14')), .0004, .20); m.K[-1][:] = PLAIN; pr.onto(m, at_, h, j=j)
        j = len(m.P); q = np.linspace(0, 6.28318, 11); r = np.where(np.arange(11) % 2, .0018, .0042); X = np.stack([r * np.sin(q), -.1098 + r * np.cos(q), q * 0 + .0004], 1); m.tris([[(0, -.1098, .0004), X[i + 1], X[i]] for i in range(10)], np.tile((0., 0., 1.), (10, 3, 1)), '#5b3f14', PLAIN, solid=False); pr.onto(m, at_, h + math.pi / 2, j=j)
    # the clapper: a staple in the crown, a strap of leather, an iron ball that has worn itself a flat
    m.tube([(s * .0052, y, 0) for s, y in ((-1, -.0745), (-1, -.0800), (-.70, -.0838), (0, -.0852), (.70, -.0838), (1, -.0800), (1, -.0745))], .0015, IRON2, METAL, 8)
    ribbon(m, [(.0002, y, z) for y, z in ((-.1010, .0016), (-.0920, .0020), (-.0860, .0030), (-.0828, .0012), (-.0828, -.0012), (-.0860, -.0030), (-.0920, -.0020), (-.1010, -.0016))], .0072, .0013, '#5a3520', CLOTH); m.box((.0066, .0024, .0060), IRON2, METAL, .0006, pos=(.0002, -.0985, 0), fine=True)
    m.tube([(0, -.1000, 0), (.0003, -.1120, 0), (.0010, -.1360, 0), (.0018, -.1500, 0)], [.0018, .0022, .0026, .0036], IRON2, METAL, 12); m.ball(.0122, IRON2, METAL, (.0020, -.1600, 0), .95, 26, 16); m.tube([(.0021, -.1705, 0), (.0021, -.1735, 0)], [.0030, .0022], IRON2, METAL, 10)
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
def clock(m):                  # mantel clock: an arched mahogany case on a mitred plinth, brass at every place a hand or a duster goes
    W1, W2, INK, BOX = '#7a3f22', '#5a2c17', '#241c18', '#d2a35c'; g = np.random.default_rng(9)
    church.hoop(m, church.box4(.1225, .0525), [(.0070, -.1350), (.0085, -.1338), (.0085, -.1240), (.0076, -.1226), (.0056, -.1220), (.0056, -.1206), (.0040, -.1190), (.0016, -.1172), (.0004, -.1146), (0, -.1118), (0, -.1100), (.0014, -.1092), (.0020, -.1076), (.0014, -.1060), (0, -.1052), (0, -.0966), (-.0010, -.0955), (-.0070, -.0955), (-.0240, -.0955)], W2, WOOD, 40, ends=(1, 0))          # the plinth, one moulding carried round four corners
    # the case: a front, a back, and one long veneer bent over from side to side
    e = lambda i, k=33: np.array([(.1010 - i, -.0975), *[((.1010 - i) * math.cos(t), .0350 + (.0795 - i) * math.sin(t)) for t in np.linspace(0, math.pi, k)], (-.1010 + i, -.0975)])
    side = lambda i: np.concatenate([np.column_stack([np.full(5, .1010 - i), np.linspace(-.0975, .0350, 6)[:-1]]), e(i)[1:-1], np.column_stack([np.full(5, -.1010 + i), np.linspace(.0350, -.0975, 6)[1:]])])
    church.skin(m, [np.column_stack([side(i), np.full(len(side(i)), z)]) for i, z in ((.0022, -.0430), (.0006, -.0424), (0, -.0408), (0, 0), (0, .0408), (.0006, .0424), (.0022, .0430))], W1, WOOD, 40, wrap=False)
    for z, s in ((.0430, 1), (-.0430, -1)):                   # each face two halves of one leaf, opened like a book
        for h in (1, -1):
            q = e(.0022); q = np.concatenate([q[:18], [(0, -.0975)]]); q = q * (h, 1); T = np.array([[q[-1], q[i], q[i + 1]] for i in range(len(q) - 2)]); T = T if s * h > 0 else T[:, ::-1]; m.tris(np.concatenate([T, np.full((*T.shape[:2], 1), z)], 2), np.tile((0., 0., float(s)), (len(T), 3, 1)), W1, WOOD, solid=False)
    line = lambda P: rgb(BOX) * (.85 + .3 * noise(P * 260))[..., None]; pr.stroke(m, [*(q * (1, 1) for q in e(.0085)[1:-1])], .0011, .0433, line, 1); [pr.stroke(m, [(s * .0790, -.0945), (s * .0790, -.0560)], .0011, .0433, line) for s in (-1, 1)]; pr.stroke(m, [(-.0790, -.0900), (.0790, -.0900)], .0011, .0433, line)          # a line of box let in round the edge
    q = np.linspace(0, 6.28318, 33); E = lambda k: np.column_stack([.0300 * k * np.cos(q), -.0722 + .0135 * k * np.sin(q)])          # and under the dial a fan of it, shaded with hot sand
    A = E(.93); O = np.array([0, -.0722]); Z = lambda X, z=.0434: np.concatenate([X, np.full((*X.shape[:-1], 1), z)], -1); T, CC = [], []
    for i in range(16):
        for a, b, c0, c1 in ((A[2 * i], A[2 * i + 1], .52, .72), (A[2 * i + 1], A[2 * i + 2], .92, 1.12)): i0, i1 = O + (a - O) * .24, O + (b - O) * .24; T += [[i0, a, b], [i0, b, i1]]; CC += [[c0, c1, c1], [c0, c1, c0]]
    m.tris(Z(np.array(T)), np.tile((0., 0., 1.), (len(T), 3, 1)), rgb(BOX) * np.array(CC)[..., None], PLAIN, solid=False); m.tris(Z(np.array([[O, O + (A[i] - O) * .24, O + (A[i + 1] - O) * .24] for i in range(32)])), np.tile((0., 0., 1.), (32, 3, 1)), rgb(W2) * .8, PLAIN, solid=False); pr.stroke(m, list(E(.97)), .0012, .0435, lambda P: rgb(W2) * .6 + 0 * P, 1)
    # the impost: it breaks forward over each pillar
    top = [(-.0004, .0205), (.0010, .0208), (.0010, .0236), (.0022, .0246), (.0034, .0262), (.0040, .0284), (.0052, .0290), (.0052, .0316), (.0042, .0326), (.0006, .0334), (-.0006, .0336)]
    for s in (-1, 1):                                         # it dies against the bezel in front, and stops short of the door behind
        V = np.array([[(s * .0725, y, .0430 + d), (s * (.1010 + d), y, .0430 + d), (s * (.1010 + d), y, -.0430 - d), (s * .0600, y, -.0430 - d)] for d, y in top]); church.skin(m, V, W2, WOOD, 40, wrap=False); E_ = V[:, 3]; c = np.array([s * .0600, .0275, -.0426]); T = np.array([[c, E_[i], E_[i + 1]] for i in range(len(E_) - 1)]); m.tris(T, np.tile((-float(s), 0., 0.), (len(T), 3, 1)), W2, WOOD, solid=False)
    [church.hoop(m, church.box4(.0100, .0085, s * .0920, .0440), top, W2, WOOD, 40, ends=(1, 1)) for s in (-1, 1)]
    for s in (-1, 1):                                         # pillars, feet, handles
        with m.at((s * .0920, -.0956, .0425)):
            pr.turned(m, [(.0074, .008), (.0066, .012), (.0070, .040), (.0068, .070), (.0060, .108)], W1, 24)
            m.lathe([(0, 0), (.0098, 0), (.0098, .0032), (.0086, .0038), (.0092, .0052), (.0092, .0070), (.0082, .0082), (.0076, .0100), (.0068, .0104)], BRASS, METAL, 28); m.lathe([(.0061, .1000), (.0072, .1006), (.0072, .1022), (.0062, .1030), (.0064, .1062), (.0080, .1100), (.0092, .1118), (.0092, .1136), (.0100, .1140), (.0100, .1162), (0, .1162)], BRASS, METAL, 28)
        for z in (-.045, .045):
            with m.at((s * .112, -.1350, z)): m.lathe([(0, -.0130), (.0060, -.0125), (.0105, -.0080), (.0115, -.0020), (.0090, .0020), (.0110, .0040), (.0110, .0060), (0, .0060)], BRASS, METAL, 22)
        with m.at((s * .1010, .0040, 0), roll=-90 * s): m.lathe([(.0150, 0), (.0150, .0012), (.0138, .0018), (.0128, .0014), (.0112, .0026), (.0080, .0032), (.0046, .0050), (.0040, .0078), (.0046, .0088), (.0030, .0100), (0, .0102)], BRASS, METAL, 28)          # a rosette, its post, and a ring that drops from it
        m.tube([(s * (.1090 + .0020 * (1 - math.cos(a)) / 2), .0040 - .0135 * (1 - math.cos(a)) + .0008, .0130 * math.sin(a) * (1 + .12 * math.cos(a))) for a in np.linspace(0, 6.28318, 33)], .00016 * np.array([10.5 + 3.5 * math.cos(a) * -1 for a in np.linspace(0, 6.28318, 33)]), BRASS, METAL, 10)
    with m.at((0, .1130, 0)): m.lathe([(0, 0), (.0170, 0), (.0170, .0032), *pr.curve([(.0156, .0038, 0), (.0100, .0062, 0), (.0066, .0105, 0), (.0056, .0150, 0)], 4)[:, :2], (.0074, .0162), (.0080, .0174), (.0074, .0188), (.0060, .0196), *pr.curve([(.0066, .0202, 0), (.0104, .0232, 0), (.0126, .0285, 0), (.0104, .0345, 0), (.0056, .0398, 0), (.0026, .0430, 0)], 4)[:, :2], (.0028, .0446), (.0016, .0464), (0, .0470)], BRASS, METAL, 30, crease=48)
    with m.at((0, .0230, .0462), pitch=90):
        m.lathe([(.0735, -.0032), (.0742, .0010), (.0736, .0040), (.0722, .0052), (.0722, .0066), (.0700, .0090), (.0672, .0092), (.0655, .0078), (.0655, .0066), (.0628, .0054), (.0612, .0040), (.0600, .0020)], BRASS, METAL, 72)          # the bezel, turned, on a hinge of its own
        m.lathe([(.0604, .0021), (.0400, .0024), (.0262, .0025), (.0256, .0020), (0, .0020)], '#ece1c4', PLAIN, 60); m.lathe([(.0268, .0023), (.0264, .0029), (.0254, .0029), (.0250, .0020)], BRASS, METAL, 48)
        for R, w in ((.0584, .00028), (.0540, .00028)): m.lathe([(R + w, .0026), (R - w, .00262)], INK, PLAIN, 72)
        for i in range(60): a = i * math.pi / 30; m.tube([(.0540 * math.sin(a), .0025, -.0540 * math.cos(a)), (.0584 * math.sin(a), .0024, -.0584 * math.cos(a))], .00022 if i % 5 else .00065, INK, PLAIN, 4)
        for i, n in enumerate(['XII', 'I', 'II', 'III', 'IIII', 'V', 'VI', 'VII', 'VIII', 'IX', 'X', 'XI']):
            a = i * math.pi / 6
            with m.at((.0445 * math.sin(a), 0, -.0445 * math.cos(a)), yaw=-math.degrees(a), pitch=-90):          # thick strokes and thin, and a foot to every one
                wd = [{'I': .0027, 'V': .0060, 'X': .0062}[c] for c in n]; x = -sum(wd) / 2; h = .0056
                for c, w in zip(n, wd):
                    for x0, x1, t in {'I': ((.5, .5, .00115),), 'V': ((.14, .5, .00120), (.86, .5, .00045)), 'X': ((.12, .88, .00120), (.88, .12, .00045))}[c]: pr.stroke(m, [(x + x0 * w, h), (x + (x0 + x1) / 2 * w, 0), (x + x1 * w, -h)], t, .0027, INK, 1)
                    for y in ((h, -h) if c != 'V' else (h,)):
                        for f in ((.5,) if c == 'I' else (.13, .87)): pr.stroke(m, [(x + f * w - .0011, y), (x + f * w + .0011, y)], .00040, .0027, INK)
                    x += w
        m.lathe([(0, .0075), (.0026, .0070), (.0034, .0050), (.0034, .0016)], BRASS, METAL, 18)
        for x in (-.0135, .0135):
            with m.at((x, .0020, .0140)): m.lathe([(.0044, 0), (.0042, .0008), (.0034, .0010), (.0031, .0002), (0, .0002)], BRASS, METAL, 20); m.lathe([(.0030, .0004), (0, .0004)], '#17110b', PLAIN, 16); m.box((.0017, .0010, .0017), IRON2, METAL, .0002, pos=(0, .0006, 0), fine=True)          # where the key goes
    for y in (.0165, .0295): m.tube([(-.0752, y - .0055, .0478), (-.0752, y + .0055, .0478)], .0021, BRASS, METAL, 12)
    m.box((.0062, .0060, .0050), BRASS, METAL, .0012, pos=(.0742, .0230, .0478), fine=True)
    # behind: a round brass door, slots to let the strike out, and the key on its hook
    with m.at((0, .0230, -.0430), pitch=-90):
        m.lathe([(.0560, -.0004), (.0566, .0014), (.0550, .0026), (.0536, .0026), (.0528, .0016), (.0400, .0016), (.0390, .0022), (.0380, .0016), (0, .0016)], '#8a6a34', METAL, 56)
        for k in range(9): a = k * 6.28318 / 9; m.box((.0022, .0004, .0130), '#120d08', PLAIN, 0, pos=(.0270 * math.sin(a), .0017, .0270 * math.cos(a))) if False else m.tube([(.0205 * math.sin(a), .0016, .0205 * math.cos(a)), (.0325 * math.sin(a), .0016, .0325 * math.cos(a))], .0012, '#120d08', PLAIN, 6, flat=.25)
        with m.at((.0460, .0016, 0)): m.lathe([(.0024, 0), (.0020, .0024), (.0044, .0034), (.0048, .0050), (.0036, .0064), (0, .0068)], BRASS, METAL, 18)
        for z in (-.012, .012): m.tube([(-.0580, .0020, z - .006), (-.0580, .0020, z + .006)], .0022, BRASS, METAL, 10)
    k = np.array([(.0, -.0520, -.0430), (0, -.0522, -.0462), (0, -.0510, -.0474), (0, -.0494, -.0472)]); m.tube(pr.curve(k, 4), .0009, IRON2, METAL, 7)
    with m.at((0, -.0522, -.0452)):                           # its two wings pierced, its square end down
        for s in (-1, 1): m.tube([(s * .0052 + .0052 * math.cos(a) * s, -.0040 + .0046 * math.sin(a), 0) for a in np.linspace(0, 6.28318, 21)], .0012, BRASS, METAL, 8)
        m.tube([(0, .0012, 0), (0, -.0046, 0), (0, -.0062, 0), (0, -.0210, 0)], [.0014, .0017, .0024, .0024], BRASS, METAL, 14); m.tube([(0, -.0105, 0), (0, -.0118, 0)], .0031, BRASS, METAL, 14); m.box((.0026, .0004, .0026), '#120d08', PLAIN, 0, pos=(0, -.0211, 0))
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
def sally(m):                  # where you take hold of the bell rope: tufts of wool tucked between its strands and clipped round, three colours winding up it; below, the tail is doubled back and seized
    w = lambda q: np.stack([.010 * np.sin(q * 5), q, .008 * np.cos(q * 4)], -1); y = np.r_[np.linspace(.40, -.80, 22), -.850, -.885]; P = w(y); e = P[-1]; a = np.linspace(0, math.pi, 9)[1:]; r = .0128
    back = w(np.linspace(-.885, -.700, 5))[1:] + (r * 2, 0, 0); P = np.concatenate([P, np.stack([e[0] + r - r * np.cos(a), e[1] - .0222 * np.sin(a), e[2] + 0 * a], 1), back]); m.tube(P, .0128, '#a98f62', pr.LAID, 12, solid=False)
    for y_, n in ((-.722, 6), (-.846, 7)):                       # twine, put on tight
        c = w(np.array(y_)) + (r, 0, 0); q = np.linspace(0, pr.TAU * n, n * 14 + 1); s = np.abs(np.cos(q)) ** .55 * np.sign(np.cos(q)); m.tube(np.stack([c[0] + s * .0262, c[1] + q / pr.TAU * .0036 - n * .0018, c[2] + np.sin(q) * .0142 * (1 - .10 * np.abs(np.cos(q)) ** 2)], 1), .0021, '#6d5a3c', pr.LAID, 5, solid=False)
    e = P[-1]; q = np.linspace(0, pr.TAU * 5, 61); m.tube(np.stack([e[0] + .0136 * np.cos(q), e[1] - .022 + q / pr.TAU * .0034, e[2] + .0136 * np.sin(q)], 1), .0019, '#efe2c4', pr.LAID, 5, solid=False); m.ball(.0126, '#8f774c', CLOTH, tuple(e), .35, 12, 6)
    rg = np.random.default_rng(3); nu, nv = 18, 60; j, i = np.meshgrid(np.arange(nv + 1), np.arange(nu + 1)); ang = lambda i, j: (i + .5 * j) / nu * pr.TAU; Y = lambda j: -.268 + j / nv * .540
    fat = lambda y: np.clip(np.minimum(y + .268, .272 - y) / .034, 0, 1) ** .55; dirs = lambda a: np.stack([np.cos(a), a * 0, np.sin(a)], -1); ch = rg.uniform(-1, 1, (3, nu, nv + 1)); ch = np.concatenate([ch, ch[:, :1]], 1)
    # corners sit deep between the tufts; each tuft comes to a soft head of its own
    lo = w(Y(j) + ch[0] * .0014 * (j > 0) * (j < nv)) + dirs(ang(i, j) + ch[1] * .06) * (.0128 + (.0128 + .0009 * ch[2]) * fat(Y(j)))[..., None]; ic, jc = i[:-1, :-1], j[:-1, :-1]; yc = Y(jc + .5); ac = ang(ic + .5, jc + .5); h = rg.uniform(-1, 1, (3, *ic.shape)); hi = w(yc - .0010 + h[0] * .0014) + dirs(ac + h[1] * .07) * (.0136 + (.0153 + .0013 * h[2]) * fat(yc))[..., None]
    band = np.floor((yc / .150 + ac / pr.TAU) * 3 + .04 * h[1]).astype(int) % 3; C = np.array([rgb(c) for c in ('#a8433a', '#efe2c4', '#3f6f86')])[band] * (1 + .12 * h[2])[..., None]; O = dirs(ang(i, j)); Oc = dirs(ac); K = [lo[:-1, :-1], lo[1:, :-1], lo[1:, 1:], lo[:-1, 1:]]; NK = [O[:-1, :-1], O[1:, :-1], O[1:, 1:], O[:-1, 1:]]
    for k in range(4):
        A, B = K[k], K[(k + 1) % 4]; T = np.stack([A, hi, B], 2).reshape(-1, 3, 3); g = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); g = norm(g); s = np.full(len(g), np.sign((g * Oc.reshape(-1, 3)).sum())); N = norm(np.stack([NK[k], Oc, NK[(k + 1) % 4]], 2).reshape(-1, 3, 3) + g[:, None] * s[:, None, None] * .30); c = C.reshape(-1, 1, 3) * np.array([.62, 1.10, .62])[None, :, None]
        if s[0] < 0: T, N = T[:, ::-1], N[:, ::-1]
        m.tris(T, N, c, CLOTH, solid=False)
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
