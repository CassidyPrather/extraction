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
        with m.at((x, .96, z), pitch=90): m.lathe([(.070, -.028), (.085, -.034), (.104, -.020), (.104, .020), (.085, .034), (.070, .028), (.066, 0), (.070, -.028)], IRON, METAL, 44)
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
def buoy(m):                   # gores of plate lapped and riveted, a hoop to take the knocks; the ferry's rope is spliced to the bow on top, its mooring shackled below
    rng = np.random.default_rng(8); PI = math.pi; K = np.array([(.001, -.52), (.10, -.515), (.27, -.45), (.41, -.30), (.485, -.12), (.50, .02), (.485, .15), (.42, .31), (.30, .46), (.185, .565), (.125, .635), (.108, .70), (.106, .80)]); prof = pr.curve([(r, y, 0) for r, y in K], 6)[:, :2]; R = lambda y: np.interp(y, prof[:, 1], prof[:, 0])
    def at(a, y, o=0.0): r = R(y); s = (R(np.asarray(y) + .004) - R(np.asarray(y) - .004)) / .008; k = 1 / np.sqrt(1 + s * s); return np.stack([np.sin(a) * (r + o * k), y - s * k * o, np.cos(a) * (r + o * k)], -1)
    dirt = lambda V: (.86 + .26 * fbm(V * 5, 3))[..., None]; bands = [(-.52, -.30, '#4b4a30', 5), (-.30, -.135, '#96382e', 4), (-.135, .012, CREAM, 3), (.012, .150, '#b8322a', 3), (.150, .186, CREAM, 1), (.186, .46, '#b8322a', 6), (.46, .80, '#b8322a', 6)]
    for y0, y1, c, n in bands:
        y = np.linspace(y0, y1, n + 1); a = np.linspace(0, 2 * PI, 49); j = len(m.P); pr.skin(m, [at(a, np.full(49, q)) for q in y], c, METAL, 60); pr.point_out(m, (0, .05, 0)); V = m.P[j]; k = dirt(V)
        m.C[j] = m.C[j] * k * ((.8 + .4 * noise(V * 9))[..., None] if y0 < -.2 else 1)
    m.lathe([(0, -.52), (.3, -.42), (.48, -.1), (.5, .1), (.3, .45), (.1, .62), (.09, .8), (0, .82)], RED, METAL, 12); pr.drop(m)
    col = lambda y: next(rgb(c) for y0, y1, c, n in bands if y <= y1)
    for lo, hi, n, a0 in ((-.40, .030, 8, .2), (.115, .56, 8, .2 + PI / 8)):               # the laps, and the rivets that close them
        for k in range(n):
            a = a0 + k * 2 * PI / n; y = np.unique(np.r_[np.linspace(lo, hi, 7), [b for b in (-.30, -.135, .012, .150, .186) if lo < b < hi]]); w = .020 / np.maximum(R(y), .1); L, M = at(a - w, y, .0052), at(a + w * .8, y, .0008); O = at(a - w, y, -.002)
            for i in range(len(y) - 1): c = col((y[i] + y[i + 1]) / 2); m.quad(L[i], L[i + 1], M[i + 1], M[i], c * 1.02, METAL, at(a, y[i], 1.) - at(a, y[i]), solid=False); t = at(a - .1, y[i]) - at(a, y[i]); m.quad(O[i], O[i + 1], L[i + 1], L[i], c * .5, METAL, t, solid=False)
            q = np.arange(lo + .03, hi - .01, .052); [rivets(m, at(np.full(1, a - .001), np.full(1, v), .003), at(np.full(1, a), np.full(1, v), 1.) - at(np.full(1, a), np.full(1, v)), .0085, col(v) * .86) for v in q]
    turn(m, [(.490, .040), (.520, .046), (.534, .060), (.534, .098), (.520, .112), (.486, .118)], IRON, 48); a = np.arange(16) * PI / 8; rivets(m, np.stack([.533 * np.cos(a), a * 0 + .079, .533 * np.sin(a)], 1), np.stack([np.cos(a), a * 0, np.sin(a)], 1), .016, IRON2); m.box((.020, .075, .085), IRON, METAL, .005, pos=(.536, .079, 0), solid=False, fine=True); rivets(m, [(.546, .079 + s, z) for s in (-.02, .02) for z in (-.026, .026)], (1, 0, 0), .009)
    for s, a0 in ((0, .62), (1, .62 + PI)):                 # whose it is
        j = len(m.P); pr.lettered(m, 'FERRY', 0, .225, .115, lambda V: np.broadcast_to(rgb(CREAM), V.shape) * (.9 + .2 * noise(V * 40))[..., None], .0062, gap=.16, thick=1.1); m.refine(j, lambda k: .035)
        M, o = m.stack[-1]
        for i in range(j, len(m.P)): V = pr.local(m, i); V = at(a0 + V[..., 0] / .455, V[..., 1], V[..., 2]); m.P[i] = V @ M.T + o; g = np.cross(m.P[i][:, 1] - m.P[i][:, 0], m.P[i][:, 2] - m.P[i][:, 0]); m.N[i] = np.repeat(norm(g * np.sign((g @ M * V[:, 0]).sum(1, keepdims=True)))[:, None], 3, 1)
    f = lambda u, v, o: at(u, v, o + .001)                    # knocks, down to primer and iron; and rust run from the hoop
    for a, y, ra, ry in ((.10, .33, .10, .022), (.24, .30, .05, .012), (.02, .29, .04, .010), (1.75, .24, .12, .030), (1.92, .28, .05, .016), (2.9, .40, .12, .024), (4.6, .27, .15, .030), (4.42, .235, .06, .014), (4.75, .32, .05, .012), (5.5, .36, .08, .026), (2.2, -.06, .11, .020), (2.02, -.03, .05, .012), (3.9, -.05, .14, .026), (3.72, -.09, .05, .012), (.7, -.08, .09, .018), (5.9, -.20, .12, .030), (1.2, -.22, .11, .026), (3.1, -.18, .09, .020), (4.2, .60, .26, .018), (1.0, .66, .30, .020)): flake(m, f, a, y, ra, ry, rng, '#54443a', '#8f5638', 13, .0022)
    for i in range(18):
        a = rng.uniform(0, 6.28); l = rng.uniform(.05, .16); w = rng.uniform(.008, .020); v = np.linspace(0, 1, 5); y = .042 - l * v; h = w * (1 - .8 * v ** 2); V = [at(a - h, y, .0022), at(a + h, y, .0022)]
        for k in range(4): m.quad(V[0][k], V[0][k + 1], V[1][k + 1], V[1][k], rgb('#a5653c') * .75 + rgb(CREAM) * .2, PLAIN, at(a, y[k], 1.) - at(a, y[k]), solid=False)
    turn(m, [(.104, .765), (.118, .772), (.150, .780), (.156, .788), (.156, .812), (.148, .820), (0, .822)], IRON, 24); a = np.arange(6) * PI / 3 + .3; hexes(m, np.stack([.128 * np.cos(a), a * 0 + .820, .128 * np.sin(a)], 1), (0, 1, 0), .017, .014, IRON2)
    m.tube(pr.curve([(-.078, .815, 0), (-.085, .90, 0), (-.055, .985, 0), (0, 1.015, 0), (.055, .985, 0), (.085, .90, 0), (.078, .815, 0)], 4), .024, IRON, METAL, 10, solid=False); [m.tube([(s * .078, .815, 0), (s * .080, .845, 0)], [.040, .026], IRON, METAL, 10, solid=False) for s in (-1, 1)]
    q = np.linspace(-.5 * PI, 1.5 * PI, 19); m.tube(np.stack([.010 * np.sin(q * .5), 1.013 + .043 * np.sin(q), .043 * np.cos(q)], 1), .016, '#a98f62', pr.LAID, 9, solid=False)          # an eye of rope
    m.tube([(0, -.50, 0), (0, -.535, 0)], [.085, .060], IRON, METAL, 12, solid=False); m.tube(pr.curve([(-.040, -.52, 0), (-.046, -.57, 0), (-.030, -.612, 0), (0, -.625, 0), (.030, -.612, 0), (.046, -.57, 0), (.040, -.52, 0)], 3), .016, IRON, METAL, 8, solid=False)
    n = 34; a, y = rng.uniform(0, 6.28, n), rng.uniform(-.47, -.27, n); P = at(a, y, .004); strands(m, P, np.stack([np.sin(a), a * 0, np.cos(a)], 1) * .5, rng, (.12, .42), .017)
    a, y = rng.uniform(0, 6.28, 46), rng.uniform(-.46, -.29, 46)                       # and barnacles
    for i in range(46):
        r = rng.uniform(.008, .017); p, w = at(a[i], y[i]), norm(at(a[i], y[i], 1.) - at(a[i], y[i])); X = norm(np.cross(w, (0, 1, .1))); Y = np.cross(w, X); k = np.arange(7) * PI / 3; D = X * np.cos(k)[:, None] + Y * np.sin(k)[:, None]; B, T = p + D * r - w * .002, p + D * r * .45 + w * r * .8; c = rgb('#b9b39c') * rng.uniform(.75, 1.05)
        for z in range(6): m.quad(B[z], B[z + 1], T[z + 1], T[z], c, STONE, D[z] + D[z + 1] + w, solid=False)
        m.tris([[T[0], T[z], T[z + 1]] for z in range(1, 5)], np.broadcast_to(w, (4, 3, 3)), '#3d3a30', PLAIN, solid=False)

@part
def holster(m):                # worn on the right hip; origin at the mouth, gun muzzle down, cut away behind so the trigger guard stands clear. The belt goes through the loop at its back
    LC, EDGE = rgb('#7a4526'), '#4d2b17'
    top = lambda z: .008 + .25 * np.clip(-z, 0, .04) - .080 * (lambda k: k * k * (3 - 2 * k))(np.clip((z - .010) / .030, 0, 1))
    def f(p):
        t = np.clip((p[:, 1] + .20) / .21, 0, 1); q = p; rx, rz = .0155 + .0145 * t, .0315 + .0255 * t ** .35; d = (np.sqrt((q[:, 0] / (rx + .0016)) ** 2 + ((q[:, 2] + .004 * t) / (rz + .0016)) ** 2) - 1) * rx * .9; d = smax(d, np.maximum((p[:, 1] - top(p[:, 2])) * .5, -.196 - p[:, 1]), .006)
        return np.maximum(d, -np.maximum((np.sqrt((q[:, 0] / (rx - .0058)) ** 2 + ((q[:, 2] + .004 * t) / (rz - .0062)) ** 2) - 1) * rx * .85, -.186 - p[:, 1]))
    N = lambda q: (lambda g: g / np.maximum(np.linalg.norm(g, axis=1, keepdims=True), 1e-6))(slope(f, q))
    def hide(p, n):            # darker where it is handled at the mouth and where it was wetted at the toe; the cylinder and the barrel have worn themselves a pale shape from inside
        k = .84 + .30 * fbm(p * (60, 45, 60), 3); k = k - .22 * np.clip((p[:, 1] + .022) / .03, 0, 1) - .16 * np.clip((-.165 - p[:, 1]) / .03, 0, 1) + .26 * np.exp(-((p[:, 1] + .062) / .030) ** 2 - ((p[:, 2] + .008) / .020) ** 2) * (np.abs(p[:, 0]) > .012); return LC * np.clip(k, .45, 1.5)[:, None]
    sculpt(m, f, (-.05, -.21, -.07), (.05, .035, .07), .0046, hide, CLOTH)
    a = np.linspace(0, 6.28318, 65); ta = lambda y: np.clip((y + .20) / .21, 0, 1); bz = lambda y: np.sin(a) * (.0315 + .0255 * ta(y) ** .35 - .0031) - .004 * ta(y); lo_, hi_ = a * 0 - .10, a * 0 + .03
    for _ in range(24): y = (lo_ + hi_) / 2; up = y > top(bz(y)); lo_, hi_ = np.where(up, lo_, y), np.where(up, y, hi_)
    m.tube(np.stack([np.cos(a) * (.0155 + .0145 * ta(y) - .0021), y - .0010, bz(y) + .0008 * np.sin(a)], 1), .0043, EDGE, CLOTH, 7, solid=False)
    P0 = np.stack([np.cos(a) * (.0155 + .0145 * ta(y)), y - .0085, bz(y) * 1.03 + .0031 * np.sin(a)], 1); P = onto(f, P0, 12); g = N(P); good = np.linalg.norm(P - P0, axis=1) < .006; k = 0
    for i in range(1, 66):                                     # sewn round the mouth, and down both sides of the welt behind
        if i == 65 or not good[i]: sewn(m, P[k:i] + g[k:i] * .0004, g[k:i], .0056, .0011) if i - k > 3 else None; k = i + 1
    y = np.linspace(-.190, -.078, 16); W = onto(f, np.stack([y * 0, y, np.interp(y, [-.19, -.01], [.034, .058])], 1), 12); W = np.stack([W[:, 0] * 0, W[:, 1], W[:, 2]], 1); rail(m, W, [(-.0048, -.004), (.0048, -.004), (.0044, .0050), (-.0044, .0050)], (1, 0, 0), (0, -.10, 1), EDGE, CLOTH); [m.tube(W + (s * .0025, 0, .0052), .0008, '#7a4526', CLOTH, 3, solid=False) for s in (-1, 1)]
    for s in (-1, 1): P = onto(f, np.stack([np.full(20, s * .02), np.linspace(-.186, -.082, 20), np.linspace(.0225, .040, 20)], 1), 14); g = N(P); sewn(m, P + g * .0004, g, .0058, .0011)
    m.tube(onto(f, np.stack([.02 * np.cos(a), a * 0 - .1935, .03 * np.sin(a)], 1), 8), .0022, EDGE, CLOTH, 5, solid=False)          # the toe is plugged
    a = np.linspace(0, 6.28318, 41); band = onto(f, np.stack([.04 * np.cos(a), a * 0 - .082, .055 * np.sin(a)], 1), 14); g = N(band); rail(m, band, [(-.0075, -.001), (.0075, -.001), (.0068, .0028), (-.0068, .0028)], (0, 1, 0), g, '#5c351d', CLOTH, caps=False)          # a strap round it, buckled on the outside, its tail tucked through a keeper
    o = band[0]; F = np.array(rounded([(-.0105, -.0112, 1), (.0105, -.0112, 1), (.0105, .0112, 1), (-.0105, .0112, 1)], 2)); F = np.concatenate([F, F[:1]]); m.tube(np.stack([F[:, 0] * 0 + o[0] + .0042, F[:, 1] + o[1], F[:, 0] + o[2]], 1), .0016, BRASS, METAL, 6, solid=False); m.tube([o + (.0040, 0, -.0105), o + (.0062, 0, 0), o + (.0046, 0, .0105)], .0012, BRASS, METAL, 5, solid=False); q = band[4] + g[4] * .0022; m.box((.0030, .0185, .0050), EDGE, CLOTH, .0008, pos=tuple(q), solid=False)
    # the loop, as the belt lies at (-.215, 0, -.03) from here: up between holster and belt, over it, down behind, and riveted to itself below
    X = lambda z, o: .1865 * np.sqrt(1 - ((z + .03) / .1365) ** 2) - .215 + o; L = np.array([(.0070, -.074), (.0055, -.050), (.0032, -.030), (.0014, .015), (.0012, .0250), (-.0012, .0290), (-.0036, .0300), (-.0062, .0285), (-.0078, .0240), (-.0078, -.018), (-.0070, -.0270), (-.0008, -.0345), (.0020, -.042), (.0036, -.066)]); d = np.gradient(L, axis=0); nn = np.stack([-d[:, 1], d[:, 0]], 1); nn /= np.linalg.norm(nn, axis=1, keepdims=True)
    zz = np.linspace(-.027, .027, 7); q = lambda s: np.stack([np.stack([X(zz * (.86 if i in (0, 13) else 1), o), np.full(7, y), zz * (.86 if i in (0, 13) else 1)], 1) for i, (o, y) in enumerate(L + nn * s * .0013)]); A, B = q(1), q(-1); C0 = np.array([.0, 0, 0])
    for V, s in ((A, 1), (B, -1)):
        T, M = [], []; G = np.cross(np.gradient(V, axis=0), np.gradient(V, axis=1)); G = norm(G); ref = A - B; G *= np.sign((G * ref * s).sum(-1, keepdims=True))
        T = np.concatenate([np.stack([V[:-1, :-1], V[1:, :-1], V[1:, 1:]], 2).reshape(-1, 3, 3), np.stack([V[:-1, :-1], V[1:, 1:], V[:-1, 1:]], 2).reshape(-1, 3, 3)]); M = np.concatenate([np.stack([G[:-1, :-1], G[1:, :-1], G[1:, 1:]], 2).reshape(-1, 3, 3), np.stack([G[:-1, :-1], G[1:, 1:], G[:-1, 1:]], 2).reshape(-1, 3, 3)])
        m.tris(T, M, LC * .92, CLOTH, solid=False)
    for k, s in ((0, -1), (6, 1)):
        for i in range(len(L) - 1): m.quad(A[i, k], A[i + 1, k], B[i + 1, k], B[i, k], EDGE, CLOTH, (0, 0, s), solid=False)
    for i, w in ((0, (0, -1, 0)), (-1, (0, -1, 0))): [m.quad(A[i, k], A[i, k + 1], B[i, k + 1], B[i, k], EDGE, CLOTH, w, solid=False) for k in range(6)]
    for z in (-.016, .016):
        for y, o in ((-.050, .0012), (-.063, .0020)): m.ball(.0036, '#b0683c', METAL, (float(X(z, o)), y, z), .55, 9, 5, solid=False)
    o = np.array([-.0165, -.180, .004]); m.tube(pr.curve([o + (.003, .004, 0), o + (-.004, -.002, .002), o + (-.006, -.016, .006), o + (-.004, -.026, .014), o + (-.003, -.018, .020), o + (-.004, -.005, .010), o + (-.0055, .001, -.002), o + (-.004, -.012, -.010), o + (-.001, -.034, -.013), o + (0, -.048, -.010)], 3), .0014, '#3f2314', CLOTH, 5, solid=False); m.ball(.0036, '#3f2314', CLOTH, tuple(o + (-.0052, 0, .003)), 1, 8, 5, solid=False)

@part
def belt(m):                   # hangs round where your hips would be
    a = np.linspace(0, 2 * np.pi, 73); R = lambda o: np.stack([(.185 + o) * np.cos(a), .0014 * np.sin(a * 6), (.135 + o) * np.sin(a)], 1); LC, LEAD = '#6a3f22', '#7e8387'; j = len(m.P)
    ribbon(m, R(0), .046, .0042, LC, CLOTH, (0, 1, 0))
    for i in range(j, len(m.P)): V = m.P[i]; y = np.abs(V[..., 1]) / .023; m.C[i] = m.C[i] * (.86 + .32 * fbm(V * (70, 30, 70), 3) - .20 * np.clip(y * 6 - 5, 0, 1))[..., None]          # creased, and dark at the edges
    for y in (-.0185, .0185): P = R(.0022) + [0, y, 0]; n = np.stack([np.cos(a) / .185, a * 0, np.sin(a) / .135], 1); sewn(m, P, norm(n), .0062, .0011)
    # loops along the front left with rounds in them: brass, and the lead showing below
    for i in range(7):
        q = math.radians(-128 - i * 8.2); c = np.array([.1895 * math.cos(q), 0, .1395 * math.sin(q)]); n = np.array([math.cos(q) / .185, 0, math.sin(q) / .135]); n /= np.linalg.norm(n); t = np.array([-n[2], 0, n[0]]); e = np.linspace(0, np.pi, 9); gone = i in (2, 5)
        ribbon(m, [tuple(c + n * ((.0088 if not gone else .0050) * math.sin(k) - .001) - t * .0088 * math.cos(k)) for k in e], .0165, .0017, '#4f2c17', CLOTH, (0, 1, 0))
        for s in (-1, 1): sewn(m, np.array([c + t * s * .0108 + n * .0006 + (0, y, 0) for y in (-.008, .008)]), n, .0040, .0010)
        if gone: continue
        with m.at(tuple(c + n * .0042)): m.lathe([(0, .0215), (.0066, .0215), (.0072, .0210), (.0072, .0196), (.0058, .0186), (.0058, -.0072), (.0054, -.0078), (.0052, -.0078)][::-1], BRASS, METAL, 14, solid=False); m.lathe([(.0053, -.0070), (.0053, -.0105), (.0048, -.0145), (.0034, -.0185), (.0015, -.0205), (0, -.0208)][::-1], LEAD, PLAIN, 14, solid=False); m.lathe([(.0028, .0214), (.0030, .0217), (0, .0218)], '#9b8d6a', METAL, 10, solid=False)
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
def churchbell(m):             # hangs from the origin and turns about x: the bell bolted up by its canons to an oak headstock, and on that the wheel its rope runs round
    V, G, OLD, FE = '#7d7a4e', '#9a8a4c', '#57504a', '#45403a'; PI = math.pi; rng = np.random.default_rng(3)
    m.box((1.96, .24, .26), WOODD, WOOD, .03, pos=(0, .10, 0), fine=True); m.box((.70, .30, .24), WOODD, WOOD, .04, pos=(0, .34, 0), fine=True)
    for s in (-1, 1):
        with m.at(roll=-90): turn(m, [(.0, s * .90), (.038, s * .90), (.038, s * 1.105), (.032, s * 1.12), (0, s * 1.12)], OLD, 16); turn(m, [(.038, s * .985), (.060, s * .985), (.062, s * .995), (.060, s * 1.005), (.038, s * 1.005)], FE, 16)
        m.box((.26, .040, .080), FE, METAL, .008, pos=(s * .852, -.036, 0), solid=False, fine=True); hexes(m, [(s * .77, -.056, 0)], (0, -1, 0), .022, .016, OLD)          # the gudgeon, let in from below
        for x in (.80, .925):
            m.box((.045, .288, .290), FE, METAL, .006, pos=(s * x, .094, 0), fine=True, solid=False); hexes(m, [(s * x, .238, z) for z in (-.09, .09)], (0, 1, 0), .020, .016, OLD)
        # stirrups: over the headstock, down both its sides, and across under it a bolt through two of the canons
        x = s * .087
        for z in (-1, 1): m.box((.056, .625, .016), FE, METAL, .005, pos=(x, .190, z * .138), fine=True, solid=False); rivets(m, [(x, y, z * .146) for y in (.06, .17, .28, .39)], (0, 0, z), .015, OLD); hexes(m, [(x, -.085, z * .146)], (0, 0, z), .034, .026, OLD)
        m.box((.056, .016, .292), FE, METAL, .005, pos=(x, .498, 0), fine=True, solid=False); bar(m, (x, -.085, -.16), (x, -.085, .16), .018, OLD, 10)
        x = s * .285; m.box((.050, .345, .272), FE, METAL, .006, pos=(x, .335, 0), fine=True, solid=False); rivets(m, [(x, y, z * .136) for y in (.24, .43) for z in (-1, 1)], [(0, 0, -1), (0, 0, 1)] * 2, .016, OLD); hexes(m, [(x, .508, z) for z in (-.07, .07)], (0, 1, 0), .022, .016, OLD)
    for a in range(6):
        with m.at((0, -.02, 0), yaw=a * 60 + 30): m.tube(pr.curve([(.05, -.19, 0), (.15, -.165, 0), (.185, -.10, 0), (.165, -.035, 0), (.10, .000, 0), (.03, .005, 0)], 2), .028, G, METAL, 9, solid=False)
    m.tube([(0, -.21, 0), (0, .02, 0)], .040, G, METAL, 10, solid=False)
    prof = [(0, -.155), (.16, -.158), (.235, -.175), (.285, -.215), (.312, -.275), (.326, -.40), (.342, -.55), (.372, -.70), (.425, -.84), (.505, -.96), (.592, -1.055), (.625, -1.105), (.622, -1.125), (.600, -1.130), (.560, -1.100), (.470, -.985), (.385, -.85), (.335, -.70), (.306, -.55), (.290, -.40), (.270, -.275), (.18, -.215), (0, -.205)]
    j = len(m.P); m.lathe(prof, V, METAL, 48, flip=None)
    for i in range(j, len(m.P)):                              # green runs from the crown and under the mouldings, and the lip is handled bright
        q = m.P[i]; a = np.arctan2(q[..., 2], q[..., 0]); g = np.clip(noise(np.stack([np.cos(a) * 7, q[..., 1] * .7, np.sin(a) * 7], -1)) * 3.4 - 1.75, 0, 1) * np.clip((q[..., 1] + 1.08) * 4, 0, 1); m.C[i] = mix_(np.broadcast_to(m.C[i], q.shape), rgb('#5b8a78'), g * .62); m.C[i] = mix_(m.C[i], rgb(G) * 1.1, np.clip((-1.06 - q[..., 1]) * 20, 0, .7))
    for y, R in ((-.292, .3175), (-.318, .3195), (-.415, .331), (-.440, .3335), (-.800, .4095), (-.822, .4195), (-.985, .5305), (-1.010, .553)): m.lathe([(R - .004, y - .009), (R + .008, y - .006), (R + .008, y + .006), (R - .004, y + .009)], G, METAL, 48, solid=False)
    for k in range(18):                                       # a band of small fish, nose to tail
        a = k * 2 * math.pi / 18; R = .332
        with m.at((R * math.sin(a), -.367, R * math.cos(a)), yaw=math.degrees(a)):
            m.ball(1.0, G, METAL, (0, 0, 0), 1, 10, 6, solid=False); j = len(m.P) - 1; c = m.point((0, 0, 0)); Rt = m.stack[-1][0]; m.P[j] = c + ((m.P[j] - c) @ Rt * (.040, .013, .008)) @ Rt.T
            t = [(-.034, 0, .004), (-.056, .015, .004), (-.056, -.015, .004)]; m.tris([t], [[(0, 0, 1)] * 3], G, METAL, solid=False)
    for s in (-1, 1): m.tube([(s * .050, -.20, 0), (s * .050, -.235, 0)], .014, FE, METAL, 8, solid=False)          # the staple its clapper swings on
    bar(m, (-.07, -.21, 0), (.07, -.21, 0), .013, OLD, 8)
    # the wheel: elm felloes in two rounds, shrouded either side to keep the rope in, on spokes halved across the headstock and stayed to it
    with m.at((.70, 0, 0), roll=-90):
        turn(m, [(.560, -.022), (.604, -.022), (.604, .022), (.560, .022), (.560, -.022)], WOODC, 40, WOOD, crease=30)
        for s in (-1, 1): turn(m, [(.578, s * .021), (.664, s * .024), (.668, s * .030), (.664, s * .040), (.578, s * .042), (.578, s * .021)], rgb(WOODC) * .92, 40, WOOD, crease=40)
        for k in range(8):                                    # where they meet, and the clenched nails
            a = k * PI / 4 + .2; u, t = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)])
            for s in (-1, 1): y = np.array([0, s * .0435, 0]); m.quad(u * .579 - t * .002 + y, u * .664 - t * .002 + y, u * .664 + t * .002 + y, u * .579 + t * .002 + y, '#2a1b10', PLAIN, y, solid=False); rivets(m, [u * r + t * b + y * .97 for r in (.60, .64) for b in (-.05, .05)], y, .008, FE)
        a = np.linspace(0, 2 * PI, 49); m.tube(np.stack([.620 * np.cos(a), a * 0, .620 * np.sin(a)], 1), .016, '#a98f62', pr.LAID, 7, solid=False)
        for k in range(4):
            with m.at(yaw=k * 45 + 22.5): m.box((1.17, .030, .062), rgb(WOODC) * rng.uniform(.9, 1.08), WOOD, .006, pos=(0, 0, 0), solid=False, fine=True); [hexes(m, [(x, s * .043, 0)], (0, s, 0), .014, .010, OLD) for x in (-.592, .592) for s in (-1, 1)]
    for s in (-1, 1):
        m.box((.050, .32, .055), WOODD, WOOD, .008, pos=(.70 + s * .043, .10, .155), solid=False, fine=True); m.box((.050, .32, .055), WOODD, WOOD, .008, pos=(.70 + s * .043, .10, -.155), solid=False, fine=True); hexes(m, [(.70 + s * .043, y, z * .183) for y in (.03, .17) for z in (-1, 1)], [(0, 0, -1), (0, 0, 1)] * 2, .018, .014, OLD)          # cleats
        P = np.array([(.40, .235, s * .08), (.44, .245, s * .10), (.660, .44, s * .345), (.672, .46, s * .372)]); m.tube(P, .013, FE, METAL, 7, solid=False); m.box((.09, .014, .05), FE, METAL, .003, pos=(.40, .226, s * .08), solid=False)
@part
def clapper(m):                # forged: an eye, a shank that thickens, the ball, and the flight below that carries it through
    with m.at(roll=90): turn(m, [(.016, -.018), (.036, -.018), (.040, -.010), (.040, .010), (.036, .018), (.016, .018)], '#57504a', 14)
    turn(m, [(.022, -.030), (.019, -.08), (.017, -.40), (.022, -.62), (.034, -.755), (.044, -.785), (.074, -.805), (.089, -.838), (.092, -.862), (.086, -.892), (.062, -.924), (.036, -.940), (.030, -.965), (.034, -1.005), (.028, -1.020), (0, -1.024)], '#45403a', 20)
    turn(m, [(.0915, -.838), (.0935, -.855), (.0915, -.872)], '#8d857a', 20)                       # bright where it strikes

@part
def ironcat(m):                # a sitting cat, 30 cm, black iron, one ear chipped
    INK = '#2c3136'
    def f(p):
        s = np.abs(p[:, 0]); r = np.stack([s, p[:, 1], p[:, 2]], 1)
        d = egg(p, (0, -.070, .020), np.array([.066, .074, .070])); d = smin(d, egg(p, (0, -.005, -.012), np.array([.046, .078, .044])), .045); d = smin(d, cone(p, (0, .040, -.022), (0, .092, -.030), .033, .034), .030)      # body, chest, neck
        d = smin(d, egg(r, (.046, -.100, .012), np.array([.034, .046, .056])), .012); d = smin(d, egg(r, (.046, -.138, -.040), np.array([.018, .013, .038])), .010)                                                       # haunch and hind foot
        d = smin(d, cone(r, (.024, .000, -.040), (.024, -.128, -.066), .0190, .0125), .014); d = smin(d, egg(r, (.024, -.139, -.076), np.array([.0165, .0125, .024])), .008)                                                 # forelegs and paws
        h = egg(p, (0, .118, -.038), np.array([.047, .040, .042])); h = smin(h, egg(r, (.022, .106, -.060), np.array([.022, .017, .020])), .014); h = smin(h, egg(p, (0, .108, -.074), np.array([.016, .012, .012])), .010); h = smin(h, egg(p, (0, .096, -.066), np.array([.013, .008, .012])), .008)
        e = r - (.030, .150, -.032); c, w = math.cos(-.38), math.sin(-.38); e = np.stack([e[:, 0] * c + e[:, 1] * w, e[:, 0] * w + e[:, 1] * c, e[:, 2]], 1); t = np.clip((e[:, 1] + .02) / .055, 0, 1); ear = np.sqrt((e[:, 0] / 1.0) ** 2 + (e[:, 2] * 1.7) ** 2) - .0195 * (1 - t) - .0030; ear = smax(ear, np.maximum(e[:, 1] - .033, -.022 - e[:, 1]), .004); ear = smax(ear, -(np.sqrt((e[:, 0]) ** 2 + ((e[:, 2] + .012) * 1.5) ** 2 + ((e[:, 1] + .002) * .62) ** 2) - .0125), .004)
        chip = np.linalg.norm((p - (-.052, .186, -.032)) / (1, 1, 1.6), axis=1) - .0135; ear = smax(ear, -np.where(p[:, 0] < 0, chip, 1.0), .002); h = smin(h, ear, .009); d = smin(d, h, .020)
        tail = np.full(len(p), 1.0); P = [(0, -.080, .070, .0165), (-.003, -.106, .094, .0165), (.002, -.128, .112, .0158), (.022, -.1375, .1155, .0150), (.048, -.138, .104, .0148), (.069, -.138, .078, .0145), (.0785, -.138, .042, .0143), (.0795, -.138, .004, .0140), (.077, -.138, -.030, .0138), (.0785, -.138, -.056, .0130), (.0805, -.1385, -.070, .0122)]          # its tail, from the root of its back round to its feet
        for a, b in zip(P, P[1:]): tail = np.minimum(tail, cone(p, a[:3], b[:3], a[3], b[3]))
        d = smin(d, tail, .007); d = smax(d, -.1505 - p[:, 1], .003); eye = np.linalg.norm((r - (.0205, .1215, -.0745)) / (1, 1, 1), axis=1) - .0088; return smax(d, -eye, .003)
    def g(p):                                                 # cast lines: toes, mouth, tufts on the chest, a seam where the mould met
        s = np.abs(p[:, 0]); L = lambda v, w: np.exp(-(v / w) ** 2); w = np.zeros(len(p))
        w += .0011 * (p[:, 1] < -.128) * (p[:, 2] < -.082) * (L(s - .0180, .0011) + L(s - .0245, .0011) + L(s - .0310, .0011)); w += .0012 * (p[:, 2] < -.078) * (L(p[:, 0], .0010) * (np.abs(p[:, 1] - .1005) < .004) + L(p[:, 1] - .0975 + .25 * s - s * s * 30, .0010) * (s < .015))
        w += .0010 * (np.abs(p[:, 1] - .02) < .06) * L(np.sin(p[:, 1] * 260 + s * 80), .22) * (p[:, 2] < -.03) * (s < .030) * .5; return f(p) + w + (fbm(p * 60, 3) - .5) * .0014 - .0004 * L(p[:, 0], .0012) * (p[:, 2] > 0)
    def col(p, n):                                            # blacked every spring; it has rusted where the blacking brush does not reach, and hands have polished its head and back
        hollow = np.clip((f(p + n * .012) / .012 - .93) * -7, 0, 1); c = rgb(INK) * (.86 + .28 * fbm(p * 22, 3))[:, None]; low = np.clip((-.112 - p[:, 1]) / .035, 0, 1); rust = np.clip(hollow * .8 + low * .55 * (fbm(p * 45 + 9, 2) > .46) + .25 * low - .16, 0, .7)[:, None] * np.where((np.abs(p[:, 0]) < .034) & (p[:, 1] > -.05) & (p[:, 1] < .085) & (p[:, 2] < -.03), .35, 1)[:, None]
        worn = np.clip(np.clip((n[:, 1] - .35) * 2, 0, 1) * np.clip((p[:, 1] - .0) / .10, 0, 1) + np.clip((p[:, 1] - .165) / .02, 0, 1) * .8 + np.exp(-((p[:, 1] - .110) / .008) ** 2) * (p[:, 2] < -.082), 0, 1)[:, None] * .55 * (np.linalg.norm(np.stack([np.abs(p[:, 0]) - .0205, p[:, 1] - .1215, p[:, 2] + .0745], 1), axis=1) > .0145)[:, None]; c = c * (1 - rust) + rgb('#74452e') * rust; return c * (1 - worn) + rgb('#767573') * worn
    sculpt(m, f, (-.125, -.16, -.115), (.125, .20, .135), .0060, col, METAL, g)
    for s in (-1, 1):
        m.ball(.0098, '#d9b13c', PLAIN, (s * .0200, .1212, -.0700), 1, 20, 12)
        with m.at((s * .0207, .1214, -.0801), pitch=-90): j = len(m.P); m.lathe([(0, .0006), (.0052, .0004), (.0056, -.0010)], '#14110c', PLAIN, 16); m.warp(lambda p, s=s: p * (1, 1, 1) + np.stack([(p[:, 0] - s * .0207) * -.62, p[:, 1] * 0, p[:, 2] * 0], 1), j)
        for k in range(3): m.tube([(s * .0150, .1040 - k * .0035, -.0780), (s * .0330, .1055 - k * .0055, -.0800), (s * .0480, .1045 - k * .0085, -.0740)], [.0011, .0008, .0004], '#8d8f8c', METAL, 5)
    m.ball(.0062, '#a8685c', PLAIN, (0, .1125, -.0850), .72, 14, 8); a = np.linspace(0, 6.28318, 49); m.tube(onto(lambda p: f(p) - .0008, np.stack([.050 * np.cos(a), .0660 + .006 * np.sin(a), -.026 + .050 * np.sin(a)], 1), 10), .0036, RED, CLOTH, 9); c = onto(f, np.array([[0, .058, -.09]]), 10)[0]; m.ball(.0088, BRASS, METAL, (0, c[1] - .004, c[2] - .006), 1, 20, 12); m.box((.0100, .0012, .0022), '#1b140a', PLAIN, 0, pos=(0, c[1] - .0085, c[2] - .0135))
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
# ---- gloves (right hand; the left is mirrored). Fingers point along -z, palm faces -x ----
GLOVE, CUFF = '#d6a24c', '#7a4526'
@part
def glove(m): sculpted.build(m)      # one skin, bent by game/hand.gd

@part
def arm(m): sculpted.arm(m)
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
        f = lambda u, v, s=s: np.stack([-s * (u - .5) * 2 * (hx(-.128 * v) + .0006), -.128 * v, s * -(L - .0016 - .0050 * np.clip(v * 5, 0, 1))], -1); m.grid(f, 4, 8, lambda V: rgb('#6b5136') * (.26 + .66 * np.clip(1 + V[..., 1] / .11, 0, 1) ** 1.6)[..., None], CLOTH)
    m.grid(lambda u, v: (lambda z, y: np.stack([(v - .5) * 2 * (face(z, y) - .0010), y, z], -1))((u - .5) * .2866, u * 0 - .122 + .003 * np.cos(u * 9)), 16, 4, '#2a1c10', CLOTH)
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
        ribbon(m, pr.curve([(face(z, -.060) + .0016, -.060, z), (face(z, -.040) + .0020, -.040, z), (max(face(z, -.020) + .0022, .0560), -.020, z), (.0585, .012, z), (.0535, .036, z), (.0420, .0435, z), (.0330, .034, z), (.0385, .012, z), (.0415, -.010, z), (.0420, -.024, z)], 3), .030, .0032, '#69391f', CLOTH, (0, 0, 1)); [m.ball(.0036, BRASS, METAL, (face(z, y) + .0034, y, z + w), .5, 10, 5) for y, w in ((-.050, -.008), (-.050, .008))]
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
    WD, OLD = '#6e3520', '#8c6420'; K = pr.curve([(.0085, .0520, 0), (.0118, .0490, 0), (.0136, .0440, 0), (.0122, .0385, 0), (.0094, .0352, 0), (.0086, .0322, 0), (.0094, .0290, 0), (.0118, .0190, 0), (.0139, .0060, 0), (.0144, -.0060, 0), (.0136, -.0210, 0), (.0116, -.0360, 0), (.0106, -.0430, 0)], 2)[:, :2]
    j = len(m.P); m.lathe([(0, .0545), (.0050, .0540), *K, (.0118, -.0440), (.0126, -.0452), (.0126, -.0474), (.0118, -.0486), (.0108, -.0492), (.0106, -.0520)], WD, WOOD, 26, solid=False)
    for i in range(j, len(m.P)): y = pr.local(m, i)[..., 1:2]; m.C[i] = m.C[i] * (1 + .55 * np.exp(-((y + .004) / .020) ** 2) + .35 * np.exp(-((y - .046) / .006) ** 2))          # paler where twenty-two years of one palm went
    m.lathe([(0, .0585), (.0030, .0583), (.0050, .0572), (.0056, .0556), (.0056, .0540), (.0050, .0532)], BRASS, METAL, 22)          # the tang, riveted over a washer
    for y in (.0330, .0305): m.lathe([(.0086, y + .0008), (.0092, y), (.0086, y - .0008)], '#3a190e', WOOD, 26)
    m.lathe([(.0108, -.0502), (.0130, -.0506), (.0136, -.0518), (.0136, -.0560), (.0130, -.0572), (.0118, -.0580), (.0118, -.0596), (.0150, -.0606), (.0168, -.0622), (.0168, -.0634), (.0150, -.0648), (.0128, -.0656), (.0124, -.0668)], BRASS, METAL, 36)
    out = pr.curve([(.0110, -.0655, 0), (.0200, -.0672, 0), (.0285, -.0720, 0), (.0338, -.0800, 0), (.0364, -.0900, 0), (.0384, -.1020, 0), (.0405, -.1140, 0), (.0436, -.1265, 0), (.0487, -.1400, 0), (.0553, -.1530, 0), (.0620, -.1636, 0), (.0662, -.1690, 0)], 2)[:, :2]; at_ = lambda y: np.interp(-np.asarray(y), -out[:, 1], out[:, 0])
    m.lathe([*out, (.0676, -.1712), (.0680, -.1728), (.0676, -.1743), (.0664, -.1750), (.0648, -.1746)], BRASS, METAL, 52)
    j = len(m.P); m.lathe([(.0648, -.1746), (.0622, -.1712), (.0580, -.1650), (.0515, -.1540), (.0450, -.1400), (.0402, -.1265), (.0372, -.1140), (.0350, -.1020), (.0328, -.0905), (.0290, -.0820), (.0210, -.0765), (0, -.0750)][::-1], '#9a7430', METAL, 38, flip=False)          # inside it was never polished
    for i in range(j, len(m.P)): y = pr.local(m, i)[..., 1:2]; m.C[i] = m.C[i] * np.interp(y, [-.172, -.160, -.120], [1.35, .80, .55])
    for y, w in ((-.0905, .0007), (-.0934, .0005), (-.1262, .0005), (-.1290, .0007), (-.1318, .0005), (-.1625, .0005), (-.1648, .0007)):          # lines turned into it, and the beads between them
        R = float(at_(y)); m.lathe([(R + .0002, y + w), (R + .00055, y + w * .5), (R + .00055, y - w * .5), (R + .0002 + w * .4, y - w)], OLD, METAL, 52)
    for h in (0, math.pi):
        j = len(m.P); pr.lettered(m, 'LONG HILL', 0, -.1152, .0108, lambda V: np.full((*V.shape[:2], 3), rgb('#5b3f14')), .0004, .20); m.K[-1][:] = PLAIN; pr.onto(m, at_, h, j=j)
        j = len(m.P); q = np.linspace(0, 6.28318, 11); r = np.where(np.arange(11) % 2, .0018, .0042); X = np.stack([r * np.sin(q), -.1098 + r * np.cos(q), q * 0 + .0004], 1); m.tris([[(0, -.1098, .0004), X[i + 1], X[i]] for i in range(10)], np.tile((0., 0., 1.), (10, 3, 1)), '#5b3f14', PLAIN, solid=False); pr.onto(m, at_, h + math.pi / 2, j=j)
    # the clapper: a staple in the crown, a strap of leather, an iron ball that has worn itself a flat
    m.tube([(s * .0052, y, 0) for s, y in ((-1, -.0745), (-1, -.0800), (-.70, -.0838), (0, -.0852), (.70, -.0838), (1, -.0800), (1, -.0745))], .0015, IRON2, METAL, 8)
    ribbon(m, [(.0002, y, z) for y, z in ((-.1010, .0016), (-.0920, .0020), (-.0860, .0030), (-.0828, .0012), (-.0828, -.0012), (-.0860, -.0030), (-.0920, -.0020), (-.1010, -.0016))], .0072, .0013, '#5a3520', CLOTH); m.box((.0066, .0024, .0060), IRON2, METAL, .0006, pos=(.0002, -.0985, 0), fine=True)
    m.tube([(0, -.1000, 0), (.0003, -.1120, 0), (.0010, -.1360, 0), (.0018, -.1500, 0)], [.0018, .0022, .0026, .0036], IRON2, METAL, 12); m.ball(.0122, IRON2, METAL, (.0020, -.1600, 0), .95, 18, 10); m.tube([(.0021, -.1705, 0), (.0021, -.1735, 0)], [.0030, .0022], IRON2, METAL, 10)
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
            m.lathe([(0, 0), (.0098, 0), (.0098, .0032), (.0086, .0038), (.0092, .0052), (.0092, .0070), (.0082, .0082), (.0076, .0100), (.0068, .0104)], BRASS, METAL, 18); m.lathe([(.0061, .1000), (.0072, .1006), (.0072, .1022), (.0062, .1030), (.0064, .1062), (.0080, .1100), (.0092, .1118), (.0092, .1136), (.0100, .1140), (.0100, .1162), (0, .1162)], BRASS, METAL, 28)
        for z in (-.045, .045):
            with m.at((s * .112, -.1350, z)): m.lathe([(0, -.0130), (.0060, -.0125), (.0105, -.0080), (.0115, -.0020), (.0090, .0020), (.0110, .0040), (.0110, .0060), (0, .0060)], BRASS, METAL, 16)
        with m.at((s * .1010, .0040, 0), roll=-90 * s): m.lathe([(.0150, 0), (.0150, .0012), (.0138, .0018), (.0128, .0014), (.0112, .0026), (.0080, .0032), (.0046, .0050), (.0040, .0078), (.0046, .0088), (.0030, .0100), (0, .0102)], BRASS, METAL, 28)          # a rosette, its post, and a ring that drops from it
        m.tube([(s * (.1090 + .0020 * (1 - math.cos(a)) / 2), .0040 - .0135 * (1 - math.cos(a)) + .0008, .0130 * math.sin(a) * (1 + .12 * math.cos(a))) for a in np.linspace(0, 6.28318, 33)], .00016 * np.array([10.5 + 3.5 * math.cos(a) * -1 for a in np.linspace(0, 6.28318, 33)]), BRASS, METAL, 10)
    with m.at((0, .1130, 0)): m.lathe([(0, 0), (.0170, 0), (.0170, .0032), *pr.curve([(.0156, .0038, 0), (.0100, .0062, 0), (.0066, .0105, 0), (.0056, .0150, 0)], 2)[:, :2], (.0074, .0162), (.0080, .0174), (.0074, .0188), (.0060, .0196), *pr.curve([(.0066, .0202, 0), (.0104, .0232, 0), (.0126, .0285, 0), (.0104, .0345, 0), (.0056, .0398, 0), (.0026, .0430, 0)], 2)[:, :2], (.0028, .0446), (.0016, .0464), (0, .0470)], BRASS, METAL, 24, crease=48)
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
INKY, HORN, RUBBER, GRIME, BRIGHT = '#27303a', '#a87a3c', '#26282a', '#4a4433', '#a9b4b8'
OLIVE, PI_ = '#434c28', math.pi
def bar(m, a, b, r, c=IRON, seg=5, kind=METAL): m.tube([a, b], r, c, kind, seg, solid=False)
def turn(m, prof, c, seg, kind=METAL, **q): m.lathe(prof, c, kind, seg, arc=360 + 1e-9, solid=False, **q)          # lathe, but with just so many sides
def rivets(m, P, N, r=.013, c=IRON2, h=.62):                 # domed heads in rows, five faces each
    P, N = np.asarray(P, float).reshape(-1, 3), np.broadcast_to(np.asarray(N, float), np.asarray(P).shape).reshape(-1, 3); N = norm(N); a = np.arange(6) * math.pi / 2.5
    if not len(P): return
    X = norm(np.cross(N, np.where(np.abs(N[:, 1:2]) < .9, [[0, 1., 0]], [[1., 0, 0]]))); Y = np.cross(N, X); D = X[:, None] * np.cos(a)[None, :, None] + Y[:, None] * np.sin(a)[None, :, None]; R = P[:, None] + D * r - N[:, None] * .002; T = P + N * r * h; M = norm(D * .75 + N[:, None])
    m.tris(np.concatenate([np.stack([R[:, i], R[:, i + 1], T], 1) for i in range(5)]), np.concatenate([np.stack([M[:, i], M[:, i + 1], N], 1) for i in range(5)]), c, METAL, solid=False)
def hexes(m, P, N, r=.016, h=.012, c=BRASS):                 # and nuts
    P, N = np.asarray(P, float).reshape(-1, 3), norm(np.broadcast_to(np.asarray(N, float), np.asarray(P).shape).reshape(-1, 3)); a = np.arange(7) * math.pi / 3 + .3
    X = norm(np.cross(N, np.where(np.abs(N[:, 1:2]) < .9, [[0, 1., 0]], [[1., 0, 0]]))); Y = np.cross(N, X); D = X[:, None] * np.cos(a)[None, :, None] + Y[:, None] * np.sin(a)[None, :, None]; R = P[:, None] + D * r - N[:, None] * .002; T = P[:, None] + D * r * .94 + N[:, None] * h; Q, W = [], []
    for i in range(6): n = norm(D[:, i] + D[:, i + 1]); f = np.repeat(n[:, None], 3, 1); Q += [np.stack([R[:, i], R[:, i + 1], T[:, i + 1]], 1), np.stack([R[:, i], T[:, i + 1], T[:, i]], 1)]; W += [f, f]
    for i in range(1, 5): Q.append(np.stack([T[:, 0], T[:, i], T[:, i + 1]], 1)); W.append(np.repeat(N[:, None], 3, 1))
    m.tris(np.concatenate(Q), np.concatenate(W), c, METAL, solid=False)
def bolts(m, n, R, y, r=.012, c=IRON, a0=0.0):               # a ring of them facing +y
    a = a0 + np.arange(n) * 6.28318 / n; hexes(m, np.stack([R * np.cos(a), a * 0 + y, R * np.sin(a)], 1), (0, 1, 0), r, r * .8, c)
def rail(m, P, prof, X, Y, c, kind=METAL, caps=True, k=None): # a section carried along P: prof is its outline in (X, Y); k: how big it is at each point
    P = np.asarray(P, float); n = len(P); X, Y = (np.broadcast_to(np.asarray(q, float), (n, 3)) for q in (X, Y)); prof = np.asarray(prof, float); k = np.broadcast_to(np.asarray(1. if k is None else k, float), n)
    if (prof[:, 0] * np.roll(prof[:, 1], -1) - np.roll(prof[:, 0], -1) * prof[:, 1]).sum() < 0: prof = prof[::-1]
    V = P[:, None] + (X[:, None] * prof[None, :, :1] + Y[:, None] * prof[None, :, 1:]) * k[:, None, None]; T, N = [], []; d = np.roll(prof, -1, 0) - prof; e = norm(np.stack([d[:, 1], -d[:, 0]], 1)); G = norm(X[:, None] * e[None, :, :1] + Y[:, None] * e[None, :, 1:]); s = len(prof)
    for j in range(s):
        l = (j + 1) % s; A, B, C_, D = V[:-1, j], V[1:, j], V[1:, l], V[:-1, l]; a, b = G[:-1, j], G[1:, j]; T += [np.stack([A, B, C_], 1), np.stack([A, C_, D], 1)]; N += [np.stack([a, b, b], 1), np.stack([a, b, a], 1)]
    if caps:
        E = ears(prof)
        for i, w in ((0, P[0] - P[1]), (-1, P[-1] - P[-2])): T.append(V[i][E]); N.append(np.broadcast_to(norm(w), (len(E), 3, 3)))
    m.tris(np.concatenate(T), np.concatenate(N), c, kind, solid=False)
def angle(m, P, sx, sz, f, t, c): rail(m, P, [(0, 0), (-f, 0), (-f, -t), (-t, -t), (-t, -f), (0, -f)], (sx, 0, 0), (0, 0, sz), c)          # angle iron up a corner of a girder
def girder(m, Y, W, D, bays, c=IRON2, f=.050, t=.014, d=.036, gus=.070):          # four angles, flat bars laid in a zigzag between them, a plate riveted over every place they meet. W, D: half its width along x and along z, at each of the heights Y
    w = lambda y: np.interp(-y, -np.asarray(Y), W); g = lambda y: np.interp(-y, -np.asarray(Y), D); base = rgb(c); y = np.linspace(Y[0], Y[-1], bays + 1); R, RN = [], []
    for sx in (-1, 1):
        for sz in (-1, 1): angle(m, np.stack([sx * np.asarray(W), Y, sz * np.asarray(D)], 1), sx, sz, f, t, base * 1.05)
    for k in range(4):
        at = [lambda q, s: np.array([s * (w(q) - .022), q, g(q) - t * .5]), lambda q, s: np.array([w(q) - t * .5, q, -s * (g(q) - .022)]), lambda q, s: np.array([-s * (w(q) - .022), q, -g(q) + t * .5]), lambda q, s: np.array([-w(q) + t * .5, q, s * (g(q) - .022)])][k]; n = np.array([(0, 0, 1.), (1., 0, 0), (0, 0, -1.), (-1., 0, 0)][k])
        for i in range(bays):
            s = 1 if (i + k) % 2 else -1; a, b = at(y[i], s), at(y[i + 1], -s); u = norm(b - a); rail(m, [a - n * .012, b - n * .012], [(-d / 2, -.005), (d / 2, -.005), (d / 2, .005), (-d / 2, .005)], np.cross(u, n), n, base * .82, caps=False)
        for i in range(1, bays):
            s = -1 if (i - 1 + k) % 2 else 1; o = at(y[i], s) + n * (t * .5 + .0035); v = norm(at(y[i], s) - at(y[i], -s)); up = np.array([0, 1., 0]); q = [(.018, gus), (-gus * .55, gus * .42), (-gus * .55, -gus * .42), (.018, -gus)]; T = [o + v * a + up * b for a, b in q]; E = np.array([[T[0], T[1], T[2]], [T[0], T[2], T[3]]]); m.tris(E, np.broadcast_to(n, E.shape), base * 1.12, METAL, solid=False)
            for p, r_ in zip(T, T[1:] + T[:1]): e = np.cross(r_ - p, n); m.quad(p, r_, r_ - n * .006, p - n * .006, base * .8, METAL, e if e @ (p - o) > 0 else -e, solid=False)
            for a, b in ((.002, gus * .55), (.002, -gus * .55)): R.append(o + v * a + up * b); RN.append(n)
    rivets(m, R, np.array(RN), .0095, base * .72)
def clevis(m, y, z, z0, c=IRON2, w=.036, r=.052, hb=.105):            # two ears with a pin through them, for the eye of a ram to turn on; z0: where they grow from
    q = np.linspace(-math.pi / 2, math.pi / 2, 5); O = [(z0, y - hb), *[(z + r * math.cos(a), y + r * math.sin(a)) for a in q], (z0, y + hb)]
    for s in (-1, 1): cut(m, O, .016, .004, c, x=s * w)
    bar(m, (-w - .022, y, z), (w + .022, y, z), .021, BRASS, 7); [hexes(m, [(s * (w + .009), y, z)], (s, 0, 0), .030, .010, IRON) for s in (-1, 1)]; m.box((.13, 2 * hb + .012, .016), c, METAL, .004, pos=(0, y, z0 + .004), fine=True, solid=False); rivets(m, [(s * .054, y + h, z0 + .012) for s in (-1, 1) for h in (.05 - hb, 0, hb - .05)], (0, 0, 1), .010)
def flake(m, f, u, v, ru, rv, rng, c, rim=None, n=8, o=.004): # where paint has come away: a ragged patch on the surface f(u, v, how far off it)
    a = np.arange(n) * 6.28318 / n + rng.uniform(0, 1); k = rng.uniform(.55 if n < 10 else .38, 1.15, n)
    for s, c_, h in ([(1.35, rim, o)] if rim else []) + [(1, c, o + (.002 if rim else 0))]:
        P = f(u + ru * s * k * np.cos(a), v + rv * s * k * np.sin(a), h); q = f(np.array([u]), np.array([v]), h)[0]; T = np.stack([np.broadcast_to(q, P.shape), P, np.roll(P, -1, 0)], 1); g = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]).sum(0); out = f(np.array([u]), np.array([v]), h + .05)[0] - q; m.tris(T, np.broadcast_to(norm(g * np.sign(g @ out)), T.shape), c_, PLAIN, solid=False)
def strands(m, P, D, rng, L=(.3, .6), w=.020, c=OLIVE, seg=4): # wet weed, hanging: from each of P, let go towards D and then down
    for p, d in zip(np.asarray(P, float), np.broadcast_to(np.asarray(D, float), np.asarray(P).shape)):
        l = rng.uniform(*L); t = np.linspace(0, 1, seg + 1); X = p + np.stack([d[0] * .06 * np.sqrt(t) + .02 * np.sin(t * 7 + rng.uniform(0, 6)) * t, d[1] * .02 * t - l * t, d[2] * .06 * np.sqrt(t) + .02 * np.sin(t * 6 + rng.uniform(0, 6)) * t], 1); a = rng.uniform(0, 3.1); e = np.array([math.cos(a), 0, math.sin(a)]); h = w * rng.uniform(.6, 1.2) * np.array([.55, 1, .85, .9, .10])[:, None] * e; k = rgb(c) * rng.uniform(.55, 1.5); i = lambda q: np.rint(q * seg).astype(int)
        m.grid(lambda u, v: X[i(v)] + h[i(v)] * (2 * u - 1)[..., None], 1, seg, k, PLAIN, True, solid=False)

@part
def h_neck(m):                 # one of five links, 0.42 long, along +y: a cup below that turns on the ball of the last, a ball above. The nape is towards +z
    turn(m, [(.066, -.052), (.098, -.040), (.120, -.008), (.120, .030), (.088, .068)], IRON2, 14); turn(m, [(.121, .000), (.127, .008), (.121, .016)], BRASS, 14)
    for s in (-1, 1):
        with m.at((s * .112, 0, 0), roll=-90 * s): turn(m, [(.043, -.02), (.043, .026), (.034, .034), (.018, .034), (0, .044)], RED, 8)
    turn(m, [(.080, .060)] + [(.088 if i % 2 else .073, .080 + i * .0340) for i in range(7)] + [(.080, .300)], '#44494c', 11, PLAIN, crease=80)
    turn(m, [(.080, .296), (.106, .300), (.109, .318), (.100, .338), (.056, .352), (.056, .372)], IRON2, 12)
    turn(m, [(.050, .362), (.079, .378), (.094, .408), (.094, .432), (.079, .462), (.050, .478)], '#7d8a90', 12, crease=80)
    for s in (-1, 1):                                        # what pulls its throat in: wire rope, a clip at each collar
        x, z = s * .062, -.104; m.tube([(x, .020, z - .010), (x, .16, z - .004), (x, .318, z - .004)], .0095, '#7f898c', METAL, 5, solid=False)
        for y in (.030, .312): m.box((.034, .036, .030), IRON, METAL, .004, pos=(x, y, z), solid=False)
    for y0, y1, r0, r1, c in ((.300, .165, .114, .142, .97), (.190, .040, .124, .154, 1.04)):          # plates down the nape, each lapped over the one below
        A = 1.06; n = 6; c = rgb(ENAM) * c; f = lambda u, v, o=0.0: (lambda q, r, e: np.stack([np.sin(q) * r, y0 + (y1 - y0) * v - e, np.cos(q) * r], -1))((2 * u - 1) * A * (1 - .10 * v), r0 + (r1 - r0) * v ** 1.6 + o, .022 * np.cos((2 * u - 1) * 1.57) * v)
        m.grid(lambda u, v: f(u, v), n, 2, c, METAL, solid=False); pr.point_out(m, (0, .2, -.05)); m.grid(lambda u, v: f(u, v, -.010), n, 1, IRON2, METAL, solid=False); pr.point_out(m, (0, .2, -.05)); m.N[-1] = -m.N[-1]
        e = f(np.linspace(0, 1, n + 1), np.ones(n + 1)); m.tube(e, .007, c * .55, METAL, 4, solid=False)
        q = np.array([.16, .5, .84]); X = f(q, q * 0 + .22); rivets(m, X, X * (1, 0, 1), .0105)
    for a in (-.55, .1, .7): f_ = lambda u, v, o: np.stack([np.sin(u) * (.132 + .07 * (.14 - v) + o), v, np.cos(u) * (.132 + .07 * (.14 - v) + o)], -1); flake(m, f_, a, .078 + .03 * a, .10, .017, np.random.default_rng(int(a * 9 + 20)), IRON2, n=7, o=.012)

EYE = [(.250, .160), (.214, .184), (.208, .170), (.170, .194), (.164, .180), (.124, .203), (.118, .190), (.060, .212), (0, .215)]          # a lighthouse lens: ring within ring, and each a prism
@part
def h_eye(m):                  # the lens
    with m.at((0, .02, -.24), pitch=-90): turn(m, EYE[:5], '#c4540f', 28, GLOW, crease=30); turn(m, EYE[4:7], '#e88a30', 24, GLOW, crease=30); turn(m, EYE[6:], '#ffffff', 24, GLOW, crease=90)
@part
def h_eye_out(m):              # the lens with nothing behind it
    with m.at((0, .02, -.24), pitch=-90): turn(m, EYE, '#33261a', 28, GLASS, crease=30)
@part
def h_eye_dead(m):             # and shot out: a tarnished bowl, the stump of the lamp, and what is left of the glass round the rim
    rng = np.random.default_rng(5)
    with m.at((0, .02, -.24), pitch=-90):
        turn(m, [(.250, .160), (.222, .080), (.160, .010), (.080, -.030), (0, -.040)], '#5d584a', 24, flip=False, crease=60); turn(m, [(.036, -.035), (.036, .030), (.030, .036), (.030, .048), (0, .050)], BRASS, 10); turn(m, [(.022, .045), (.024, .062), (.010, .060)], '#20211f', 9, GLASS)
        for i in range(11):
            a = i * 6.28318 / 11 + rng.uniform(-.1, .1); w = rng.uniform(.13, .27); l = rng.uniform(.035, .125) * (1.3 if i % 3 == 0 else 1); q = lambda r, b, y: np.array([r * math.cos(b), y, r * math.sin(b)]); A, B, C_ = q(.248, a - w, .160), q(.248, a + w, .160), q(.248 - l, a + rng.uniform(-.12, .12), .160 + l * .62)
            for n, o in ((1, .004), (-1, 0)): g = np.cross(C_ - A, B - A); g = norm(g * np.sign(g[1])) * n; m.tris([[A + g * o, B + g * o, C_ + g * o]], [[g] * 3], '#8fa3a8' if n > 0 else '#5e6f72', GLASS, solid=False)

@part
def h_head(m):                 # a ship's lamp with a beak; looks along -z; origin in the back of the skull, where the neck's last ball sits
    rng = np.random.default_rng(3); prof = np.array([(.150, -.090), (.205, -.062), (.246, -.022), (.272, .030), (.285, .095), (.287, .200), (.287, .330)]); R = lambda y: np.interp(y, prof[:, 1], prof[:, 0]); L = lambda a, y, o=0.0: np.stack([np.cos(a) * (R(y) + o), .02 + np.sin(a) * (R(y) + o), -np.asarray(y, float)], -1)          # its skin: a round it from the right side up, y how far forward
    with m.at((0, .02, 0), pitch=-90):
        turn(m, [(0, -.090), *prof], ENAM, 28); turn(m, [(.2895, .100), (.2895, .128)], rgb(ENAM) * .84, 28)
        for y, r in ((-.052, .236), (-.016, .272), (.020, .294)): turn(m, [(r - .055, y - .011), (r, y), (r - .055, y + .011)], IRON2, 24, crease=80)          # fins, to shed the lamp's heat
        turn(m, [(.280, .318), (.300, .322), (.306, .336), (.306, .420), (.298, .440), (.268, .446), (.249, .405)], INKY, 28, crease=50); turn(m, [(.3065, .350), (.313, .369), (.3065, .388)], RED, 28, crease=80)          # the bezel
        a = np.arange(12) * math.pi / 6 + .2; hexes(m, np.stack([.283 * np.cos(a), a * 0 + .4425, .283 * np.sin(a)], 1), (0, 1, 0), .0100, .009, BRASS)
        for r, y in ((.211, .428), (.167, .438), (.121, .447)): turn(m, [(r + .009, y - .022), (r, y + .002), (r - .009, y - .022)], '#2a2119', 28)          # what holds the prisms apart
        turn(m, [(0, .452), (.050, .456), (.058, .462), (.058, .472), (.048, .484), (.026, .490), (0, .491)], '#15171a', 18)          # and what keeps you from seeing the filament: it is as well not to look
        for a in (math.pi / 2, math.pi * 7 / 6, math.pi * 11 / 6): m.tube([(.05 * math.cos(a), .466, .05 * math.sin(a)), (.17 * math.cos(a), .462, .17 * math.sin(a)), (.270 * math.cos(a), .446, .270 * math.sin(a))], .0075, '#15171a', METAL, 5, solid=False)
    for a0, n in ((.116, 26), (.305, 24)): a = np.arange(n) * 6.28318 / n; a = a[np.sin(a) < (.45 if a0 < .2 else .9)]; P = L(a, a * 0 + a0, .003); rivets(m, P, P * (1, 1, 0) - (0, .02, 0), .0085, '#8d8a7c')
    for s in (-1, 1):                                        # the black stripe over the eye, and the plumes it runs out into
        t = np.linspace(0, 1, 9); y = .318 - .340 * t; A = lambda k: (math.pi / 2 - s * (math.pi / 2 - np.interp(t, [0, .5, 1], [.62, .74, .80]) - k * np.interp(t, [0, .4, 1], [.05, .20, .30]))); f = lambda u, v: (lambda i: L(A(1.)[i] * u + A(-.6)[i] * (1 - u), y[i], .0045))(np.rint(v * 8).astype(int)); m.grid(f, 3, 8, INKY, METAL, solid=False); pr.point_out(m, (0, .02, -.1))
        for k, (x0, h, L_, w) in enumerate(((.150, .150, 1.02, .050), (.105, .190, .80, .044), (.175, .100, .58, .036))):
            q = np.linspace(0, 1, 8); P = np.stack([s * (x0 - .03 * q + .10 * (k == 2) * q * q), .02 + h + .075 * np.sin(q * 2.2) - .20 * q ** 2.2, -.03 + L_ * q], 1); T = norm(np.gradient(P, axis=0)); X = norm(np.cross(T, (s * .45, 1, 0))); Y = np.cross(X, T); Y = Y * np.sign(Y[:, 1:2]); rail(m, P, [(-w / 2, 0), (0, -.005), (w / 2, 0), (0, .008)], X, Y, rgb(INKY) * (1, 1.3, .8)[k], k=np.interp(q, [0, .15, .5, .85, 1], [.7, 1, .92, .5, .06]))
        with m.at((s * .130, .188, -.022), roll=-38 * s): m.box((.125, .030, .060), IRON2, METAL, .006, solid=False, fine=True); hexes(m, [(-.042, .015, 0), (.042, .015, 0)], (0, 1, 0), .012, .010)          # clamped, as you'd clamp a cart spring
        with m.at((s * .270, .02, -.33), roll=-90 * s): turn(m, [(.082, 0), (.078, .030), (.060, .052), (.045, .056)], IRON2, 16); turn(m, [(.060, .070), (.060, .084), (.050, .094), (.026, .096), (.022, .110), (0, .110)], BRASS, 12); bolts(m, 5, .042, .094, .008, IRON)          # the pivots of the lid
        O = [(-.215, -.175), (-.150, -.215), (-.215, -.262), (-.262, -.305), (-.300, -.352), (-.338, -.345), (-.345, -.300), (-.330, -.255), (-.350, -.205), (-.330, -.150)]; cut(m, rounded([(*q,) for q in O], 2), .020, .004, IRON2, x=s * .172)          # cheeks, that both jaws are pinned in
        for y in (-.28, -.32): hexes(m, [(s * .182, y, -.30)], (s, 0, 0), .022, .014, BRASS)
        rivets(m, [(s * .183, -.185, -.235), (s * .183, -.185, -.305), (s * .183, -.222, -.270)], (s, 0, 0), .012); m.box((.10, .030, .13), IRON2, METAL, .006, pos=(s * .165, -.196, -.270), solid=False, fine=True)
    for y in (-.28, -.32): bar(m, (-.186, y, -.30), (.186, y, -.30), .0135, BRIGHT, 8)
    with m.at((0, 0, .02), pitch=128.7):                     # what the neck comes up into: a housing, and a rubber boot in it
        turn(m, [(.172, -.110), (.172, -.010), (.160, .014), (.128, .022), (.118, .010)], IRON2, 20); turn(m, [(.134, .010), (.146, .026), (.126, .036), (.136, .050), (.114, .060), (.104, .052), (.104, -.03)], RUBBER, 16, PLAIN, crease=80); bolts(m, 8, .148, .018, .0125)
    with m.at((0, .285, -.056)):                             # the lamp's chimney; the lid slides clear before it
        turn(m, [(.080, -.050), (.074, .040), (.066, .048), (.066, .066)], IRON2, 14); turn(m, [(.108, .060), (.112, .068), (.100, .082), (.050, .108), (.018, .114), (.016, .130), (0, .132)], IRON2, 14); turn(m, [(.066, .058), (.108, .060)], '#121416', 14, PLAIN); turn(m, [(.0785, .004), (.083, .012), (.0775, .020)], RED, 14)
    with m.at((-.305, .02, -.385)):                          # the bezel swings on a hinge, and is held shut by three dogs
        for y in (-.045, .045): m.tube([(0, y - .022, 0), (0, y + .022, 0)], .017, IRON2, METAL, 8, solid=False)
        bar(m, (0, -.085, 0), (0, .085, 0), .010, BRASS, 7)
    for a in (-.95, .12, 1.05):
        P = L(np.array(a), np.array(.330), .012); n = np.array([math.cos(a), math.sin(a), 0]); bar(m, P + (0, 0, .045), P + (0, 0, -.095), .0095, BRASS, 6); t = np.array([-n[1], n[0], 0]); m.tube([P - (0, 0, .088) - t * .030 + n * .008, P - (0, 0, .094), P - (0, 0, .088) + t * .030 + n * .008], [.010, .012, .010], BRASS, METAL, 5, solid=False)
    f = lambda u, v, o: L(u, v, o); S_ = lambda a, y, ra, ry, c, rim=None: flake(m, f, a, y, ra, ry, rng, c, rim, o=.003)
    for a, y, ra, ry in ((-.35, .27, .10, .024), (-.75, .22, .07, .017), (3.6, .25, .13, .026), (3.9, .15, .08, .020), (.25, .175, .06, .018), (2.95, .06, .07, .016), (1.9, .29, .09, .014)): S_(a, y, ra, ry, IRON2, '#a4552f')
    for a, y, l in ((-.35, .27, .19), (3.6, .25, .22), (2.95, .06, .15), (.25, .175, .16)):          # rust has run down from each
        q = np.linspace(0, 1, 6)[1:]; s = -1 if math.cos(a) > 0 else 1; m.grid(lambda u, v: L(a + s * (.05 + l * 2.2 * v), y + (u - .5) * .022 * (1 - .8 * v), .0025), 1, 5, lambda V: np.broadcast_to(rgb('#9a6a44') * .55 + rgb(ENAM) * .45, V.shape), PLAIN, solid=False); pr.point_out(m, (0, .02, -.15))
    pass

@part
def h_lid(m):                  # the upper lid; turns about x at its origin, the middle of the eye. Its edge comes down to a point: a scowl
    edge = lambda u: .10 - .27 * np.exp(-((u - .5) / .150) ** 2) + .05 * np.exp(-((u - .5) / .40) ** 2); g = lambda u, e, R: np.stack([R * np.cos(u * np.pi), R * np.sin(u * np.pi) * np.sin(e), -R * np.sin(u * np.pi) * np.cos(e)], -1); f = lambda u, v, o=0.0: g(u, edge(u) * (1 - v) + 1.5 * v, .335 + o); c = '#36424c'
    m.grid(f, 24, 7, c, METAL, solid=False); pr.point_out(m, (0, 0, 0)); m.grid(lambda u, v: f(u, v, -.012), 16, 4, IRON, METAL, solid=False); pr.point_out(m, (0, 0, 0)); m.N[-1] = -m.N[-1]
    q = np.linspace(.015, .985, 25); m.tube(f(q, q * 0, -.004), .0145, RED, METAL, 6, solid=False); m.tube(f(q[::3], q[::3] * 0 + 1, -.005), .009, IRON2, METAL, 4, solid=False)
    q = np.linspace(.10, .90, 15); q = q[np.abs(q - .5) > .03]; P = f(q, q * 0 + .09, .001); rivets(m, P, P, .0095, IRON2)
    e = np.linspace(-.02, 1.42, 10); P = g(e * 0 + .5, e, .3375); T = norm(np.gradient(P, axis=0)); rail(m, P, [(-.030, -.004), (.030, -.004), (.024, .009), (-.024, .009)], (1, 0, 0), norm(P), rgb(IRON2) * 1.1); rivets(m, g(np.full(5, .5), np.linspace(.12, 1.25, 5), .3465), g(np.full(5, .5), np.linspace(.12, 1.25, 5), 1.), .010, BRASS)
    for u, e_, a, b in ((.27, .55, .035, .16), (.70, .85, .03, .10), (.16, .9, .03, .12)): flake(m, lambda x, y, o: g(x, y, .335 + o), u, e_, a, b, np.random.default_rng(int(u * 99)), '#8a4b2c', n=9)

@part
def h_beak(m):                 # one jaw, hinged at the origin, along -z; the other is turned over. They are geared together there, so that they part as one
    s_ = np.array([.135, .172, .205, .262, .37, .52, .70, .88, 1.02, 1.12]); H = np.array([.004, .010, .058, .078, .073, .060, .044, .028, .014, .002]); W = np.array([.118, .112, .098, .082, .067, .053, .040, .027, .014, .002]); sag = lambda s: -.012 * (s / 1.12) ** 2; b = -.015
    ringat = lambda s, h, w, e=0.0: np.stack([np.array([-1, -.98, -.66, -.16, .16, .66, .98, 1, .5, -.5, -1]) * (w + e), sag(s) + b + np.array([0, .30, .76, 1, 1, .76, .30, 0, 0, 0, 0]) * (h - b + e), np.full(11, -s)], 1)
    V = [ringat(s, h, w) for s, h, w in zip(s_, H, W)]; skinned = lambda V, c, **k: (pr.skin(m, V, c, **k), pr.point_out(m, (0, 0, -.5)))
    tone = np.tile(rgb(HORN), (len(V), 10, 1)) * np.interp(np.arange(len(V)), [0, 1, 3, 9], [.55, .66, 1, .9])[:, None, None] * np.array([1, 1.06, .92, 1, .92, 1.06, 1, 1, 1, 1])[:, None]; tone[:, 3] = rgb(INKY); tone[:, 7:] = rgb('#1b1c1d'); pr.skin(m, [V[0] * (0, 0, 1) + (0, b + .008, 0)] + V, '#ffffff', PLAIN, 34, tone)          # inside it is black, and the ridge is bare iron
    tip = np.array([.80, .84, .90, .97, 1.04, 1.10, 1.122]); hh, ww = np.interp(tip, s_, H), np.interp(tip, s_, W); pr.skin(m, [ringat(s, h, w, e) for s, h, w, e in zip(tip, hh, ww, (.0035, .006, .006, .0055, .005, .003, .0005))], '#c3c8c4', METAL, 34)          # shod with steel, and kept bright by what it is used for
    S = np.linspace(.25, 1.03, 25); w, zt = np.interp(S, s_, W) - .002, -S; y0 = sag(S) + b
    for s in (-1, 1):                                        # teeth
        T, N = [], []
        for i in range(24):
            A, B = np.array([s * w[i], y0[i], zt[i]]), np.array([s * w[i + 1], y0[i + 1], zt[i + 1]]); C_ = A * .30 + B * .70 + (0, -.017, 0); D = (A + B) / 2 - (s * .012, 0, 0); T += [[A, B, C_], [A, C_, D], [B, D, C_]]; n1 = np.array([s, 0, 0]); N += [[n1] * 3, [(-s, -.3, .5)] * 3, [(-s, -.3, -.5)] * 3]
        m.tris(T, N, BRIGHT, METAL, solid=False)
        q = np.array([.225, .262, .33, .42, .51, .60, .69]); X = np.stack([s * (np.interp(q, s_, W) * .985), sag(q) + b + .012, -q], 1); rivets(m, X, (s, .15, 0), .0085)
        o = np.array([.300, .345, .395, .345]); X = np.stack([s * (np.interp(o, s_, W) * .86 + .003), sag(o) + np.interp(o, s_, H) * np.array([.52, .70, .60, .42]), -o], 1); m.tris([X[[0, 1, 2]], X[[0, 2, 3]]], [[(s, .55, 0)] * 3] * 2, '#17181a', PLAIN, solid=False)          # a nostril
        cut(m, rounded([(-.175, -.0145, 1), (-.175, .012), (-.12, .012), (-.05, .013), (0, .018), (.018, 0), (0, -.0145), (-.05, -.0145, 1)], 2), .030, .003, IRON2, x=s * .112)          # an arm each side, under the lamp
        with m.at((s * .098, 0, 0), roll=-90 * s): turn(m, [(.020, 0), (.020, .034), (0, .034)], IRON2, 9)
        a = np.arange(20) * 6.28318 / 20 + .157; r = np.where(np.arange(20) % 4 < 2, .0235, .0165); cut(m, np.stack([r * np.cos(a), r * np.sin(a)], 1), .016, .002, BRASS, x=s * .146)
    m.box((.215, .024, .030), IRON2, METAL, .004, pos=(0, -.001, -.150), fine=True, solid=False)
    rng = np.random.default_rng(7); f = lambda u, v, o: np.stack([np.sign(u) * (np.interp(np.abs(u) * 0 + v, s_, W) * .90 + .003 + o * .8), sag(v) + b + (np.interp(v, s_, H) - b) * np.abs(u), -v], -1)
    for u, v, a, l in ((.42, .47, .16, .035), (-.40, .60, .18, .05), (.45, .72, .15, .03), (-.46, .30, .10, .02), (.36, .235, .12, .018)): flake(m, f, u, v, a, l, rng, '#5b3a26', n=7, o=.002)
_Z = np.linspace(-1.02, 1.38, 97)
def _hull(k): q = np.interp(_Z, *zip(*k)); return np.convolve(np.pad(q, 7, 'edge'), np.ones(15) / 15, 'valid')
_W = _hull([(-1.02, .10), (-.92, .25), (-.72, .41), (-.45, .52), (-.10, .55), (.30, .50), (.70, .36), (1.05, .21), (1.38, .05)])
_T = _hull([(-1.02, .20), (-.92, .33), (-.72, .47), (-.45, .57), (-.10, .60), (.30, .53), (.70, .40), (1.05, .27), (1.38, .17)])
_B = _hull([(-1.02, -.06), (-.92, -.20), (-.72, -.34), (-.45, -.41), (-.10, -.42), (.30, -.36), (.70, -.22), (1.05, -.04), (1.38, .12)])
def S(a, t, o=0.0):            # its skin: a round it from the right side up, t from nose to tail, o off it
    a, t = np.broadcast_arrays(np.asarray(a, float), np.asarray(t, float)); z = -1.02 + 2.40 * t; w, T, B = (np.interp(z, _Z, q) for q in (_W, _T, _B)); y0 = B * .45 + T * .55; s, c = np.sin(a), np.cos(a); h = np.where(s > 0, T - y0, y0 - B); p = lambda q: np.sign(q) * np.abs(q) ** .88
    n = np.stack([c * h, s * w, 0 * z], -1); n = n / np.maximum(np.linalg.norm(n, axis=-1, keepdims=True), 1e-9); return np.stack([p(c) * w, y0 + p(s) * h, z], -1) + n * np.asarray(o, float)[..., None] if np.ndim(o) else np.stack([p(c) * w, y0 + p(s) * h, z], -1) + n * o
def out_(a, t): return norm(S(a, t, .05) - S(a, t))

@part
def h_body(m):                 # origin at the hips' centre
    rng = np.random.default_rng(8); PI = math.pi
    m.grid(lambda u, v: S(-PI - .45 + u * (PI + .9), v), 17, 14, lambda V: rgb('#36424c') * np.clip(1.0 + .5 * V[..., 1:2], .72, 1.05), METAL, solid=False); pr.point_out(m, (0, .08, .15))
    def plate(a0, a1, t0, t1, c, o0=.004, o1=.028, tip=.24, nu=6, nv=2, back=False):          # one lapped plate: its fore edge under the last, its after edge round, thick, and standing proud
        e = lambda u: 1 - tip * (2 * np.abs(u - .5)) ** 2.6; f = lambda u, v, o=0.0: S(a0 + (a1 - a0) * u, t0 + (t1 - t0) * v * e(u), o0 + (o1 - o0) * v + o); mid = S((a0 + a1) / 2, (t0 + t1) / 2, -.3)
        m.grid(f, nu, nv, lambda V: c * np.clip(.90 + .22 * V[..., 1:2], .74, 1.04), METAL, solid=False); pr.point_out(m, mid); q = np.linspace(0, 1, nu + 1); A, B = f(q, q * 0 + 1), f(q, q * 0 + 1, -.017)
        T = np.concatenate([np.stack([A[:-1], A[1:], B[1:]], 1), np.stack([A[:-1], B[1:], B[:-1]], 1)]); n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n *= np.sign(n[:, 2:3] + 1e-9); m.tris(T, np.repeat(norm(n)[:, None], 3, 1), c * .55, METAL, solid=False)
        q = np.array([.14, .5, .86]); None if back else rivets(m, f(q, np.array([.78, .84, .78])), out_(a0 + (a1 - a0) * q, np.full(3, (t0 + t1) / 2)), .0105, c * .62)
        return f
    rows = [(.79, .985), (.665, .85), (.54, .725), (.415, .60), (.29, .475), (.165, .35), (.04, .225)]; F = []
    for r_, (t0, t1) in enumerate(rows):
        lo = [-.05, -.12, -.20, -.28, -.34, -.62, -1.25][r_]; n = [6, 8, 9, 10, 10, 11, 11][r_]; w = (PI - 2 * lo) / n
        for i in range(n + r_ % 2):
            a = lo + (i - .5 * (r_ % 2)) * w; b = a + w; a, b = max(a, lo), min(b, PI - lo); back = abs((a + b) / 2 - PI / 2) < .42; k = rng.random()
            if t0 > .28 and .27 < min((a + b) / 2, PI - (a + b) / 2) < .62: continue          # nobody sees under the wings
            c = rgb(ENAM) * rng.uniform(.88, 1.03) if not (back and r_ < 6) else rgb('#73828c') * rng.uniform(.9, 1.1)
            if (r_, i) == (4, 8): c = rgb('#9b4a33')                                  # one replaced, and never painted
            if (r_, i) == (2, 1): c = rgb('#6d7d86')
            f = plate(a - .012, b + .012, t0, t1, c, back=back)
            if k < .34 and not back: F.append((f, k))
    for f, k in F:                                            # chipped along the after edge, and weeping rust from it
        u = rng.uniform(.25, .75); flake(m, f, u, .86, rng.uniform(.10, .22), .07, rng, IRON2, '#9a5230', 7, .003)
    for s in (-1, 1):
        side = lambda a: a if s > 0 else PI - a
        t = np.linspace(.10, .90, 15); a = np.interp(t, [.08, .2, .35, .9], [-.78, -.55, -.36, -.12]); P = S(side(a), t, .016); T = norm(np.gradient(P, axis=0)); N = out_(side(a), t); rail(m, P, [(-.022, -.014), (.022, -.014), (.017, .022), (-.017, .022)], np.cross(N, T), N, RED); q = t[1:-1]; rivets(m, S(side(a[1:-1]), q, .037), N[1:-1], .0095, BRASS)          # where white meets black, a red rubbing strake, as on a ship
        for i, (t0, l) in enumerate(((.29, .42), (.305, .26), (.46, .60), (.47, .34), (.64, .50), (.655, .28), (.19, .30), (.77, .40))):          # and what has run down under it
            a0 = np.interp(t0, [.08, .2, .35, .9], [-.78, -.55, -.36, -.12]); m.grid(lambda u, v: S(side(a0 - .02 - l * v), t0 + (u - .5) * .0085 * (1.15 - v ** 2), .004), 1, 4, '#5e4437' if i % 2 else '#5d5f58', PLAIN, solid=False); pr.point_out(m, (0, .08, .1))
        for t0 in (.22, .38, .56, .72):                       # belly frames
            q = np.linspace(-.45, -PI / 2 + .02, 7); P = S(side(q), np.full(7, t0), .001); N = out_(side(q), np.full(7, t0)); rail(m, P, [(-.026, -.004), (.026, -.004), (.026, .010), (-.026, .010)], (0, 0, 1), N, '#48555f', caps=False); q = np.linspace(-.55, -1.5, 6); [rivets(m, S(side(q), np.full(6, t0 + d), .010), out_(side(q), np.full(6, t0)), .0095, '#5d6a73') for d in (0,)]
        # its wings, folded: long blades of spring steel, pointed, each lying on the one below
        blades = [(.20, .30, 1.00, .10, .030, INKY, .115), (.36, .28, 1.10, .12, .040, INKY, .120), (.52, .27, 1.16, .10, .050, '#36454f', .120), (.28, .27, .80, .02, .062, STEEL, .125), (.46, .25, .86, .02, .072, '#6d8696', .125), (.64, .24, .90, .02, .080, STEEL, .120), (.40, .23, .60, 0, .094, '#8398a5', .120), (.58, .22, .62, 0, .102, '#75899a', .115)]
        for a0, t0, t1, drop, o, c, w in blades:
            q = np.array([0, .14, .30, .46, .62, .78, .90, 1]); t = t0 + (t1 - t0) * q; tt = np.minimum(t, .90); A = side(a0 - .10 * q); P = S(A, tt, o + .012 * q); P[:, 2] += (t - tt) * 2.40; P[:, 1] -= drop * q ** 3; P[:, 0] += s * .05 * q ** 3 * (t1 > 1); N = out_(A, tt); T = norm(np.gradient(P, axis=0)); X = norm(np.cross(N, T)); Y = np.cross(T, X); Y *= np.sign((Y * N).sum(1, keepdims=True))
            rail(m, P, [(-w / 2, -.004), (-w * .06, -.008), (w / 2, -.004), (w * .10, .012), (-w * .02, .012)], X, Y, rgb(c) * rng.uniform(.94, 1.08), k=np.interp(q, [0, .12, .55, .82, .94, 1], [.62, .95, 1.0, .80, .42, .05]))
        c0 = S(side(.40), .235, .10); n0 = out_(side(.40), .235)                      # and the hinge they all turn on
        with m.at(tuple(c0), roll=-90 * s + math.degrees(math.asin(n0[1])) * s): turn(m, [(.190, -.09), (.190, .000), (.176, .022), (.110, .034), (.104, .048), (.052, .052), (.048, .078), (0, .082)], IRON2, 16); turn(m, [(.1905, -.018), (.199, -.008), (.1905, .004)], RED, 16); bolts(m, 8, .143, .028, .014, BRASS)
    for k, x in enumerate((-2, -1, 0, 1, 2)):                 # tail
        q = np.linspace(0, 1, 7); P = np.stack([x * (.045 + .075 * q), .165 - .012 * abs(x) - .10 * q ** 1.5, 1.16 + (.62 - .05 * abs(x)) * q], 1); rail(m, P + (0, .012 * (k % 2), 0), [(-.05, -.003), (0, -.007), (.05, -.003), (0, .011)], (1, 0, 0), (0, 1, .2), INKY if k % 2 else STEEL, k=np.interp(q, [0, .6, .85, 1], [.7, 1, .7, .05]))
    with m.at((0, .13, 1.17), pitch=78): turn(m, [(.125, -.10), (.125, .02), (.105, .04), (0, .045)], IRON2, 14); bolts(m, 6, .085, .040, .011)
    with m.at((0, .12, -.98), pitch=-45):                     # what the neck stands in
        turn(m, [(.300, -.40), (.304, -.30), (.294, -.18), (.268, -.095), (.236, -.058)], rgb(ENAM) * .93, 22); turn(m, [(.300, -.402), (.314, -.394), (.316, -.370), (.303, -.360)], IRON2, 22); a = np.arange(22) * 2 * PI / 22; rivets(m, np.stack([.297 * np.cos(a), a * 0 - .185, .297 * np.sin(a)], 1), np.stack([np.cos(a), a * 0 + .15, np.sin(a)], 1), .0115, '#8d8a7c'); turn(m, [(.248, -.080), (.248, -.030), (.238, -.018), (.160, -.012), (.150, .010), (.132, .014), (.124, -.004), (.124, -.06)], IRON2, 24, crease=50); bolts(m, 12, .202, -.016, .015, BRASS); turn(m, [(.2485, -.066), (.257, -.055), (.2485, -.044)], RED, 24)
        turn(m, [(.05, -.05), (.079, -.034), (.094, -.012), (.094, .012), (.079, .042), (.05, .058)], BRIGHT, 14, crease=80); turn(m, [(.13, -.055), (0, -.055)], '#15171a', 12, flip=False)
    with m.at((0, -.38, .05)):                                # the ring the legs slew in: two flanges, and between them a slot that the necks of the yokes run round
        turn(m, [(.300, .24), (.420, .150), (.432, .146), (.432, .118), (.415, .112), (.27, .112)], IRON2, 24, crease=30); turn(m, [(.27, .115), (.255, .06), (.255, -.06), (.27, -.115)], '#1a1d20', 24); turn(m, [(.27, -.112), (.400, -.112), (.414, -.118), (.414, -.142), (.395, -.150), (.250, -.156), (.225, -.180), (.130, -.190), (.120, -.215), (0, -.220)], IRON2, 24, crease=30)
        turn(m, [(.4325, .124), (.440, .132), (.4325, .140)], BRASS, 24)
        with m.at(pitch=180): bolts(m, 10, .372, .151, .013, IRON, .1); bolts(m, 6, .180, .186, .013, BRASS); bolts(m, 1, .001, .220, .034, BRASS)
    for x, z, yaw in ((-.32, -.40, 0), (.32, -.40, 0), (0, .62, 0)):          # and what their rams push against
        with m.at((x * .45, -.58, z * .45), yaw=math.degrees(math.atan2(*(np.array([(-1.25, -1.10), (1.25, -1.10), (0, 1.75)][0 if x < 0 else 1 if x else 2]))))):
            with m.at((0, 0, 0), pitch=90): clevis(m, 0, 0, -.052, IRON)
    for i, x in enumerate((-.075, 0, .075)):                  # hoses: out of the ring, up the breast in two saddles, into the neck
        c = [RUBBER, '#7a2a22', RUBBER][i]; P = pr.curve([(x * 1.6, -.46, -.345), (x * 1.6, -.480, -.47), (x * 1.5, -.475, -.66), (x * 1.3, -.405, -.90), (x * 1.15, -.265, -1.085), (x * 1.0, -.165, -1.165), (x * .95, -.110, -1.165), (x * .95, -.095, -1.125)], 1); m.tube(P, .019, c, PLAIN, 6, solid=False)
        for a, b in ((P[0] + (0, 0, .03), P[0] - (0, 0, .035)), (P[-1] + (0, .035, .035), P[-1] - (0, .006, .012))): m.tube([a, b], .027, BRASS, METAL, 6, solid=False)
    for z, y, r in ((-.66, -.475, 5), (-.985, -.350, 42)):
        with m.at((0, y, z), pitch=r): m.box((.32, .016, .036), IRON2, METAL, .004, pos=(0, -.026, 0), solid=False, fine=True); [m.box((.030, .13, .030), IRON2, METAL, .004, pos=(s * .140, .045, 0), solid=False) for s in (-1, 1)]; hexes(m, [(s * .140, -.033, 0) for s in (-1, 1)], (0, -1, 0), .013, .010)
    with m.at((0, .43, .33), pitch=6):                        # on its back a withy creel, for what it has picked up
        n, k = 26, 9; a = np.linspace(0, 2 * PI, n + 1); y = np.linspace(0, .46, k + 1); R = np.interp(y, [0, .12, .34, .46], [.235, .285, .315, .335]); W = np.array([[(-1) ** (i + j) for i in range(n)] + [(-1) ** j] for j in range(k + 1)]) * .009
        V = np.stack([(R[:, None] + W) * np.cos(a), np.repeat(y[:, None], n + 1, 1), (R[:, None] + W) * np.sin(a)], -1); tone = np.array([[.62 + .42 * ((i + j) % 2) for i in range(n)] for j in range(k)]) * rng.uniform(.88, 1.1, (k, 1)); pr.skin(m, V[::-1], '#b58c55', CLOTH, 60, tone[::-1][..., None] * np.ones(3)); pr.point_out(m, (0, .2, 0)); turn(m, [(.322, .45), (.225, .05), (0, .05)], '#4d3b22', 16, CLOTH, flip=False)
        q = np.linspace(0, 2 * PI, 27); [m.tube(np.stack([(.338 + .013 * np.cos(q * 6.5 * 1 + o)) * np.cos(q), .468 + .013 * np.sin(q * 6.5 + o), (.338 + .013 * np.cos(q * 6.5 + o)) * np.sin(q)], 1), .018, c, CLOTH, 4, solid=False) for o, c in ((0, '#c09a62'), (PI, '#9a7541'))]
        for s in (-1, 1):                                     # strapped down, to eyes on the hull
            for z in (-.15, .15):
                x = math.sqrt(.352 ** 2 - z * z); P = np.array([(s * (x - .03), .485, z), (s * (x + .012), .46, z), (s * (x - .010), .25, z), (s * (x - .045), .08, z), (s * (x + .035), -.03, z), (s * (x + .085), -.115, z)]); T = norm(np.gradient(P, axis=0)); rail(m, P, [(-.023, -.003), (.023, -.003), (.023, .004), (-.023, .004)], (0, 0, 1), np.cross((0, 0, 1), T) * -s, '#5d3a22', CLOTH); m.box((.012, .050, .062), BRASS, METAL, .003, pos=(s * (x + .006), .30, z), solid=False)
        m.tube([(-.10, .10, .05), (-.17, .62, .10), (-.20, .80, .115)], .012, WOODD, WOOD, 5, solid=False); m.tube(pr.curve([(-.20, .80, .115), (-.21, .86, .12), (-.25, .885, .13), (-.285, .855, .135), (-.28, .82, .13)], 2), .013, '#c08a4a', WOOD, 5, solid=False); m.tube([(-.10, .10, .05), (-.155, .50, .09), (-.178, .66, .105)], [.05, .042, .012], '#2f3a4a', CLOTH, 6, solid=False)          # somebody's umbrella
        with m.at((.13, .50, -.05), yaw=30, roll=-28, pitch=14): m.box((.30, .36, .030), '#a8843c', WOOD, .008, solid=False); [m.quad((-.115, -.145, z), (.115, -.145, z), (.115, .145, z), (-.115, .145, z), '#c8bfa4', PLAIN, (0, 0, z), solid=False) for z in (-.017, .017)]          # a picture, in its frame
        with m.at((.0, .47, .20), pitch=60): turn(m, [(.10, .0), (.115, .10), (.121, .104), (.106, .100), (.095, .01), (0, .01)], '#a8542f', 14)

@part
def h_thigh(m):                # 1.95 long, along -y; the hip's pin along x, the outside of the knee towards -z
    rng = np.random.default_rng(4); w = lambda y: np.interp(-np.asarray(y), [.16, 1.74], [.148, .092]); d = lambda y: np.interp(-np.asarray(y), [.16, 1.74], [.138, .084])
    with m.at(roll=90): turn(m, [(.10, -.236), (.150, -.236), (.166, -.220), (.166, -.12), (.150, -.10), (.150, .10), (.166, .12), (.166, .220), (.150, .236), (.10, .236)], IRON2, 14, crease=40)
    rail(m, [(0, -.03, 0), (0, -.14, 0), (0, -.24, 0)], [(-.158, -.120), (-.130, -.148), (.130, -.148), (.158, -.120), (.158, .120), (.130, .148), (-.130, .148), (-.158, .120)], (1, 0, 0), (0, 0, 1), IRON2, k=[.92, 1, 1])
    girder(m, [-.20, -1.72], [w(-.2), w(-1.72)], [d(-.2), d(-1.72)], 5)
    m.tube([(0, -.2, 0), (0, -.66, 0), (0, -.72, 0), (0, -1.20, 0), (0, -1.26, 0), (0, -1.75, 0)], [.030, .030, .062, .062, .030, .030], '#7a2f28', METAL, 10, solid=False); [turn(m, [(.062, y - .014), (.068, y - .012), (.068, y + .012), (.062, y + .014)], BRASS, 10) for y in (-.78, -1.14)]          # inside it, a flask of oil for the rams
    rail(m, [(0, -1.62, 0), (0, -1.68, 0), (0, -1.78, 0)], [(-.118, -.075), (-.095, -.100), (.095, -.100), (.118, -.075), (.118, .075), (.095, .100), (-.095, .100), (-.118, .075)], (1, 0, 0), (0, 0, 1), IRON2, k=[.90, 1, 1])
    q = np.linspace(-PI_ * .5, PI_ * .5, 9)
    for s in (-1, 1):                                         # the fork that holds the knee
        cut(m, [(-.082, -1.66), (-.090, -1.80), *[(.106 * math.sin(a), -1.95 - .106 * math.cos(a)) for a in np.linspace(-1.4, 1.4, 7)], (.090, -1.80), (.082, -1.66)], .032, .005, IRON2, x=s * .136); hexes(m, [(s * .151, -1.72, z) for z in (-.045, .045)], (s, 0, 0), .015, .012)
        with m.at((s * .150, -1.95, 0), roll=-90 * s): turn(m, [(.066, 0), (.064, .012), (.040, .016), (.040, .030)] + ([(.030, .034), (0, .034)] if s < 0 else [(.043, .032), (.043, .058), (.036, .062)]), BRASS, 10)
    P = pr.curve([(.120, -.24, .055), (.150, -.32, .060), (.138, -1.10, .050), (.128, -1.62, .046), (.150, -1.74, .044), (.194, -1.82, .036), (.194, -1.90, .010), (.194, -1.95, 0)], 1); m.tube(P, .013, '#9a5a34', METAL, 6, solid=False)          # the pipe down to the knee, and the union it turns in
    for y in (-.44, -.98, -1.50): m.box((.034, .034, .050), IRON, METAL, .004, pos=(float(w(y)) + .012, y, .052), solid=False)
    m.tube([(.194, -1.83, .030), (.194, -1.87, .020)], .021, BRASS, METAL, 6, solid=False)
    for y in (-.70, -.90): clevis(m, y, .24, float(d(y)) + .002, hb=.094)                        # where the rams from the hull and to the shin take hold
    c0 = rgb(ENAM)                                            # greaves over the top of it, lapped, the last of them black
    for i, (y0, y1, c) in enumerate(((-.86, -1.34, rgb(INKY)), (-.52, -.98, c0 * .95), (-.17, -.64, c0))):
        A = 1.55; f = lambda u, v, o=0.0: (lambda q, y: np.stack([np.sin(q) * (w(y) + .034 + .016 * v + o), y, -np.cos(q) * (d(y) + .046 + .022 * v + o)], -1))((2 * u - 1) * A * (1 - .12 * v), y0 + (y1 - y0) * v * (1 - .24 * np.abs(2 * u - 1) ** 2.0))
        m.grid(f, 8, 3, lambda V: c * (.93 + .10 * fbm(V * 5, 2))[..., None], METAL, solid=False); pr.point_out(m, (0, y0 - .2, .05)); m.grid(lambda u, v: f(u, v, -.010), 6, 1, rgb(IRON) * .8, METAL, solid=False); pr.point_out(m, (0, y0 - .2, .05)); m.N[-1] = -m.N[-1]
        q = np.linspace(0, 1, 9); m.tube(f(q, q * 0 + 1, -.004), .0085, c * .62 if i else RED, METAL, 4, solid=False); [m.tube(f(np.full(3, u), np.linspace(0, 1, 3), -.004), .0070, c * .62, METAL, 3, solid=False) for u in (0, 1)]; q = np.linspace(.08, .92, 6); X = f(q, q * 0 + .80); rivets(m, X, X * (1, 0, 1), .0115, c * .6 + .08); q = np.array([.04, .96]); X = f(np.repeat(q, 2), np.tile([.15, .5], 2)); rivets(m, X, X * (1, 0, 1), .0115, c * .6 + .08)
        for u, v, a, l in ((.30, .93, .10, .045), (.74, .55, .05, .035), (.52, .97, .07, .025)): flake(m, f, u + .06 * i, v, a, l, rng, IRON2, '#9a5230', 7, .003)
    strands(m, [(.09, -1.60, .06)], (0, 0, 1), rng, (.12, .2), .012)

@part
def h_shin(m):                 # 3.3 long, along -y; the knee is what to shoot
    rng = np.random.default_rng(6); w = lambda y: np.interp(-np.asarray(y), [.17, 1.45], [.112, .070])
    with m.at(roll=90): turn(m, [(.05, -.114), (.118, -.114), (.128, -.104), (.150, -.092), (.166, -.060), (.172, 0), (.166, .060), (.150, .092), (.128, .104), (.118, .114), (.05, .114)], RED, 20, crease=50); turn(m, [(.1705, -.014), (.177, -.008), (.177, .008), (.1705, .014)], BRASS, 20)
    with m.at((.214, 0, 0), roll=-90): turn(m, [(.036, .0), (.043, .004), (.043, .026), (.030, .034), (0, .040)], BRASS, 10)
    rail(m, [(0, -.10, 0), (0, -.17, 0), (0, -.26, 0)], [(-.108, -.090), (-.090, -.112), (.090, -.112), (.108, -.090), (.108, .090), (.090, .112), (-.090, .112), (-.108, .090)], (1, 0, 0), (0, 0, 1), RED, k=[.80, 1, 1])
    y = np.linspace(-1.05, 1.62, 9)                          # a cap over the front of the knee
    f = lambda u, v, o=0.0: (lambda b, x: np.stack([x, np.sin(b) * (.196 - .5 * x * x + o), -np.cos(b) * (.196 - .5 * x * x + o)], -1))(-1.05 + 2.55 * v, (2 * u - 1) * .100 * np.interp(v, [0, .3, .7, 1], [.55, 1, .95, .4])); m.grid(f, 4, 8, ENAM, METAL, solid=False); pr.point_out(m, (0, 0, .1)); m.grid(lambda u, v: f(u, v, -.010), 2, 6, IRON, METAL, solid=False); pr.point_out(m, (0, 0, .1)); m.N[-1] = -m.N[-1]
    q = np.linspace(0, 1, 10); [m.tube(f(q * 0 + u, q, -.004), .007, rgb(ENAM) * .6, METAL, 4, solid=False) for u in (0, 1)]; X = f(np.array([.5, .5, .2, .8]), np.array([.10, .90, .38, .38])); rivets(m, X, X + (0, 0, 0), .013); flake(m, f, .55, .55, .22, .10, rng, IRON2, '#9a5230', 9, .003)
    girder(m, [-.22, -1.42], [w(-.22), w(-1.42)], [w(-.22), w(-1.42)], 5, f=.040, t=.012, d=.030, gus=.056); clevis(m, -.28, .25, .110)
    m.tube([(0, -.2, 0), (0, -1.5, 0)], .030, '#2a3036', METAL, 7, solid=False)
    turn(m, [(.040, -1.36), (.094, -1.36), (.104, -1.372), (.104, -1.40), (.088, -1.42), (.080, -1.56), (.088, -1.575), (.088, -1.61), (.066, -1.625)], IRON2, 14, crease=35)          # girder into tube
    with m.at((0, -1.361, 0)): bolts(m, 4, .0835, 0, .012, BRASS, PI_ / 4)
    R = lambda y: np.interp(-np.asarray(y, float), [1.6, 2.9, 3.05, 3.14, 3.30], [.066, .062, .068, .094, .102]); H = np.array([-1.62, -2.30, -2.92, -3.05, -3.14, -3.298]); turn(m, [(float(R(y)), y) for y in H] + [(.084, -3.298), (.082, -3.25), (.05, -3.22)], '#4e5a63', 14, crease=30)
    n = 14; a = np.linspace(0, 2 * PI_, n + 1); up = -2.46 + .085 * np.sin(a + 1) + .045 * np.sin(a * 3) + .02 * np.sin(a * 5 + 2)          # silt, dried on as high as it has waded; a tide line above it
    V = []
    for v in (0, .07, .5, .72, .85, .97, 1): y = up + (-3.27 - up) * v; r = R(y) + (.0018 if v == 0 else .0045); V.append(np.stack([r * np.cos(a), y, r * np.sin(a)], 1))
    j = len(m.P); pr.skin(m, V, GRIME, STONE, 60, np.array([1.55, 1.12, 1, .95, .9, .85])[:, None, None] * np.ones((6, n, 3))); pr.point_out(m, (0, -2.9, 0)); m.C[j] = m.C[j] * (.80 + .5 * fbm(m.P[j] * (9, 4, 9), 2))[..., None]
    for yy, c in ((-1.72, RED), (-2.12, IRON2)): turn(m, [(.063, yy - .034), (.074, yy - .030), (.074, yy + .030), (.063, yy + .034)], c, 14)
    for s in (-1, 1): m.box((.040, .046, .030), IRON2, METAL, .004, pos=(s * .088, -2.12, 0), solid=False, fine=True); hexes(m, [(s * .090, -2.12, .015), (s * .090, -2.12, -.015)], [(0, 0, 1), (0, 0, -1)], .012, .010)
    for yaw in (180,):                                     # how deep: decimetres, as on a ship's stem
        for k, t in enumerate(('14', '12')):
            j = len(m.P)
            with m.at((0, -2.03 - .27 * k + .02, .0), yaw=yaw + 90): pr.lettered(m, t, 0, 0, .092, lambda V: np.broadcast_to(rgb(ENAM), V.shape), .0022, thick=1.15); pr.onto(m, lambda y: np.interp(-y, [0, 9], [.0655, .0655]), 0, j=j)
    P = pr.curve([(.226, 0, 0), (.226, -.05, .012), (.215, -.14, .030), (.160, -.26, .040), (.128, -.36, .040), (.112, -.80, .034), (.094, -1.30, .028), (.112, -1.42, .024), (.100, -1.58, .015), (.084, -1.75, 0), (.082, -2.4, 0), (.086, -3.0, 0), (.104, -3.10, 0)], 1); m.tube(P, .0125, '#9a5a34', METAL, 6, solid=False); m.tube([(.224, -.075, .017), (.219, -.115, .024)], .020, BRASS, METAL, 6, solid=False); m.tube([(.098, -3.06, 0), (.104, -3.12, 0)], .020, BRASS, METAL, 6, solid=False)          # the pipe on from the knee, to the grease cup of the ankle
    for y in (-.62, -1.12): m.box((.030, .030, .046), IRON, METAL, .004, pos=(float(w(y)) + .008, y, .034), solid=False)
    a = rng.uniform(0, 6.28, 7); strands(m, np.stack([.076 * np.cos(a), a * 0 - 2.10, .076 * np.sin(a)], 1), np.stack([np.cos(a), a * 0, np.sin(a)], 1), rng, (.16, .50), .015); a = rng.uniform(0, 6.28, 4); strands(m, np.stack([.090 * np.cos(a), a * 0 - 1.42, .090 * np.sin(a)], 1), np.stack([np.cos(a), a * 0, np.sin(a)], 1), rng, (.12, .28), .012); a = rng.uniform(0, 6.28, 5); strands(m, np.stack([.072 * np.cos(a), a * 0 - 2.72, .070 * np.sin(a)], 1), np.stack([np.cos(a), a * 0, np.sin(a)], 1) * 1.3, rng, (.12, .30), .013, '#5a5f34')
    q = np.linspace(0, 1, 11); th_ = q * 9.5 + 1; m.tube(np.stack([(.070) * np.cos(th_), -2.10 + .05 * np.sin(q * 8) - .02 * q, .070 * np.sin(th_)], 1) * (1.13, 1, 1.13), .012, OLIVE, PLAIN, 4, solid=False)

@part
def h_barrel(m):               # a ram: this end is pinned at the origin, and the rod slides in the other, along +y
    with m.at(roll=90): turn(m, [(.022, -.026), (.048, -.024), (.048, .024), (.022, .026)], IRON2, 11)
    rail(m, [(0, .03, 0), (0, .085, 0)], [(-.024, -.030), (.024, -.030), (.024, .030), (-.024, .030)], (1, 0, 0), (0, 0, 1), IRON2, caps=False)
    turn(m, [(0, .070), (.050, .072), (.055, .080), (.055, .115), (.046, .120), (.046, .565), (.056, .570), (.056, .612), (.050, .620), (.036, .624), (.034, .640), (.024, .642)], ENAM, 12, crease=35)
    for y in (.128, .555): turn(m, [(.0465, y - .011), (.0515, y), (.0465, y + .011)], BRASS, 12, crease=80)
    with m.at((0, .619, 0)): bolts(m, 4, .043, 0, .0085, IRON, .78)
    m.tube(pr.curve([(.046, .100, 0), (.070, .100, 0), (.076, .130, 0), (.076, .340, 0), (.076, .565, 0), (.070, .592, 0), (.050, .592, 0)], 1), .0085, '#9a5a34', METAL, 4, solid=False); m.box((.026, .022, .022), IRON, METAL, .003, pos=(.064, .34, 0), solid=False)
    for y in (.100, .592): m.tube([(.050, y, 0), (.066, y, 0)], .014, BRASS, METAL, 6, solid=False)
    f = lambda u, v, o: np.stack([(.046 + o) * np.sin(u), v, (.046 + o) * np.cos(u)], -1); [flake(m, f, u, v, .35, .035, np.random.default_rng(int(v * 99)), IRON2, '#9a5230', 6, .0025) for u, v in ((.4, .30),)]
@part
def h_rod(m):
    with m.at(roll=90): turn(m, [(.022, -.026), (.044, -.024), (.044, .024), (.022, .026)], IRON2, 11)
    turn(m, [(.026, .030), (.034, .036), (.034, .060), (.026, .064)], IRON2, 8); m.tube([(0, .02, 0), (0, .66, 0)], .021, BRIGHT, METAL, 9, solid=False)

@part
def h_yoke(m):                 # what holds a hip: turns with it. The pin along x, the hull towards +z
    O = [(.300, -.095), (.300, .095), (.200, .145), *[(.190 * math.cos(a), .190 * math.sin(a)) for a in np.linspace(1.15, 2 * PI_ - 1.15, 10)], (.200, -.145)]
    for s in (-1, 1):
        cut(m, O, .034, .007, IRON2, x=s * .264)
        with m.at((s * .281, 0, 0), roll=-90 * s): turn(m, [(.138, -.004), (.132, .014), (.090, .022), (.084, .034), (.060, .036), (0, .056)], INKY, 14, crease=30); turn(m, [(.1385, 0), (.146, .005), (.137, .010)], RED, 14); bolts(m, 6, .110, .016, .0125, BRASS)
        rail(m, [(s * .250, 0, .19), (s * .150, 0, .30), (s * .07, 0, .34)], [(-.012, -.085), (.012, -.085), (.012, .085), (-.012, .085)], (.6, 0, s * .8), (0, 1, 0), IRON2)
    m.box((.560, .190, .044), IRON2, METAL, .008, pos=(0, 0, .285), solid=False, fine=True); rivets(m, [(s * x, y, .262) for s in (-1, 1) for x in (.13, .21) for y in (-.065, .065)], (0, 0, -1), .014)
    with m.at((0, 0, .30), pitch=90): turn(m, [(.110, .0), (.110, .030), (.092, .040), (.088, .17)], BRIGHT, 14)

@part
def h_foot(m):                 # the ankle, 0.17 up: a ball the shin's cup sits on, and a hub the toes are hinged in
    turn(m, [(.0, .076), (.040, .064), (.066, .036), (.076, 0), (.066, -.030), (.052, -.040), (.056, -.044)], BRIGHT, 14, crease=80); turn(m, [(.052, -.030), (.074, -.034), (.118, -.040), (.124, -.046), (.124, -.056), (.112, -.060), (.04, -.060)], '#5b5f58', 15, crease=30); turn(m, [(.04, -.086), (.108, -.086), (.114, -.094), (.106, -.112), (0, -.114)], GRIME, 12, STONE)
    turn(m, [(.040, -.04), (.040, -.10)], IRON, 8)
    for k in range(3):
        a = k * 2.0944; hexes(m, [(.092 * math.sin(a + 1.047), -.042, -.092 * math.cos(a + 1.047))], (0, 1, 0), .016, .012, BRASS)

@part
def h_toe(m):                  # one of three on a foot, along -z, origin at its hinge
    mud = lambda k: rgb(GRIME) * k; sec = lambda w, h: [(-w, -h * .7), (-w * .7, -h), (w * .7, -h), (w, -h * .7), (w * .82, h * .7), (w * .5, h), (-w * .5, h), (-w * .82, h * .7)]
    knuckle = lambda y, z, r, w, c=IRON2: (bar(m, (-w, y, z), (w, y, z), r, c, 8), bar(m, (-w - .012, y, z), (w + .012, y, z), r * .5, BRASS, 6))
    bar(m, (-.040, 0, 0), (.040, 0, 0), .027, IRON2, 9)
    def bone(a, b, w, h, c, k):
        a, b = np.array(a, float), np.array(b, float); d = b - a; up = norm(np.cross(d, (-1, 0, 0))); up *= np.sign(up[1]); q = np.array([0, .12, .88, 1])[:, None]; rail(m, a + d * q, sec(w, h), (1, 0, 0), up, c, k=k)
    bone((0, -.004, -.010), (0, .052, -.250), .042, .034, '#6b6552', [.75, 1.0, .84, .7]); bone((0, .052, -.250), (0, -.038, -.500), .036, .029, '#625a46', [.8, 1.0, .85, .7]); knuckle(.052, -.250, .037, .044); knuckle(-.040, -.505, .034, .040)
    m.box((.108, .036, .150), RUBBER, PLAIN, .008, pos=(0, -.099, -.545), solid=False, fine=True); rail(m, [(0, -.040, -.52), (0, -.084, -.545)], [(-.036, -.040), (.036, -.040), (.036, .040), (-.036, .040)], (1, 0, 0), (0, 0, 1), IRON2, caps=False)          # a rubber sole
    P = pr.curve([(0, -.040, -.505), (0, -.022, -.600), (0, -.030, -.720), (0, -.066, -.840), (0, -.116, -.930)], 2); q = np.linspace(0, 1, len(P)); T = norm(np.gradient(P, axis=0)); rail(m, P, [(-.026, .0), (-.018, -.024), (.018, -.024), (.026, .0), (.012, .028), (-.012, .028)], (1, 0, 0), np.cross(T, (-1, 0, 0)) * np.sign(np.cross(T, (-1, 0, 0))[:, 1:2]), '#a7a08c', k=np.interp(q, [0, .2, .6, 1], [.95, 1.1, .75, .06]))          # a forged claw
    for s in (-1, 1): m.tube([(s * .020, .030, -.030), (s * .020, .098, -.235), (s * .020, .092, -.285), (s * .018, .006, -.500)], .0070, BRIGHT, METAL, 3, solid=False)          # the wires that close it
    m.box((.060, .018, .026), BRASS, METAL, .003, pos=(0, .096, -.258), solid=False)
# ---- small life ----
def bill(m, o):                # a gull's: the upper half hooked over the lower, which has the red spot the chicks peck at; and an eye each side, ringed
    o = np.array(o, float); OC = '#e2a02e'; q = np.array([0, .25, .5, .72, .88, 1]); z = -.070 * q; U = o + np.stack([q * 0, np.array([.0010, .0012, .0008, -.0018, -.0068, -.0145]), z], 1); D = o + np.stack([q * 0, np.array([-.0012, -.0022, -.0036, -.0060, -.0088, -.0106]), z * .90], 1)
    rail(m, U, [(-.0118, 0), (.0118, 0), (.0112, .0050), (.0062, .0108), (-.0062, .0108), (-.0112, .0050)], (1, 0, 0), (0, 1, 0), OC, CLOTH, k=[1.05, .92, .80, .70, .48, .08]); rail(m, D, [(-.0106, 0), (.0106, 0), (.0086, -.0062), (.0030, -.0092), (-.0030, -.0092), (-.0086, -.0062)], (1, 0, 0), (0, 1, 0), rgb(OC) * .93, CLOTH, k=[1.0, .86, .78, .78, .55, .10])
    rail(m, (U + D) / 2, [(-.0096, -.0022), (.0096, -.0022), (.0096, .0022), (-.0096, .0022)], (1, 0, 0), (0, 1, 0), '#4a2f1c', CLOTH, k=[1.05, .92, .80, .66, .40, .05])
    for s in (-1, 1): m.ball(.0030, '#c0331f', PLAIN, tuple(o + (s * .0050, -.0112, -.0480)), 1, 8, 5); m.tube([o + (s * .0088, .0062, -.026), o + (s * .0078, .0056, -.034)], .0011, '#5d3d18', PLAIN, 4, solid=False)
def gulleye(m, p, s):          # pale, with a red rim, set a little forward
    p = np.array(p, float); m.ball(.0074, '#b4532f', PLAIN, tuple(p - (s * .0016, 0, 0)), 1, 10, 7); m.ball(.0066, '#ecd98e', PLAIN, tuple(p), 1, 10, 7); m.ball(.0040, '#15130f', PLAIN, tuple(p + (s * .0040, .0004, -.0008)), 1, 9, 6)
@part
def gull(m):
    f = lambda p: smin(smin(egg(p, (0, 0, .02), np.array([.068, .064, .170])), egg(p, (0, .030, -.165), np.array([.040, .040, .050])), .060), cone(p, (0, .012, .14), (0, .012, .25), .030, .012), .05)
    sculpt(m, f, (-.10, -.09, -.24), (.10, .09, .29), .011, lambda p, n: np.where((n[:, 1:2] > .35) & (p[:, 2:3] > -.10), rgb('#aeb8bd'), rgb('#f6f3ea')), CLOTH)
    bill(m, (0, .030, -.204))
    for s in (-1, 1): gulleye(m, (s * .0325, .043, -.1815), s); sweep(m, [(s * .022, -.050, .06), (s * .022, -.058, .14), (s * .022, -.045, .20)], [.006, .005, .004], '#dba08a', seg=6)
    for i in range(7): a = (i - 3) * .17; m.grid(lambda u, v, a=a, i=i: np.stack([np.sin(a) * (.02 + .17 * v) + (u - .5) * .042 * (1 - .3 * v), .012 - .0015 * abs(i - 3) + v * 0, .20 + np.cos(a) * .17 * v], -1), 2, 3, lambda V: np.where(V[..., 2:3] > .335, rgb('#d9dcda'), rgb('#f6f3ea')), CLOTH, True)
@part
def gull_sit(m):               # the same bird with its wings folded; y = 0 is what it stands on
    up = np.array([0, .165, 0]); c_, s_ = math.cos(.24), math.sin(.24); lean = lambda p: (lambda q: np.stack([q[:, 0], q[:, 1] * c_ + q[:, 2] * s_, q[:, 2] * c_ - q[:, 1] * s_], 1))(p - up); back = lambda q: np.stack([q[:, 0], q[:, 1] * c_ - q[:, 2] * s_, q[:, 2] * c_ + q[:, 1] * s_], 1) + up          # its chest is higher than its tail
    rng = np.random.default_rng(2); WHITE, GREY, BLACK = '#f6f3ea', '#a3aeb5', '#262b2f'
    def f(p):
        q = lean(p); body = egg(q, (0, 0, .015), np.array([.070, .066, .150])); neck = cone(q, (0, .020, -.090), (0, .098, -.078), .050, .036); head = egg(p, (0, .303, -.118), np.array([.036, .037, .047]))
        return smin(smin(smin(body, neck, .06), head, .035), cone(q, (0, .004, .12), (0, .000, .19), .034, .018), .05)
    sculpt(m, f, (-.09, .06, -.20), (.09, .36, .26), .0095, WHITE, CLOTH)
    wing = lambda p: (lambda q: smin(egg(q, (.044, .018, .012), np.array([.034, .050, .125])), cone(q, (.040, .024, .08), (.028, .022, .150), .028, .012), .04))((lambda q: np.stack([np.abs(q[:, 0]), q[:, 1], q[:, 2]], 1))(lean(p)))          # folded: a grey shield down each side
    sculpt(m, wing, (-.10, .05, -.16), (.10, .28, .32), .0095, GREY, CLOTH)
    N = lambda p: norm(slope(wing, p)); blade = [(-.5, 0), (.5, 0), (.12, .16), (-.12, .16)]
    for s in (-1, 1):
        def feather(a, b, w, c, drop=0., out=(1, .35, 0), t0=.7): q = np.linspace(0, 1, 7)[:, None]; P = np.array(a) * (1 - q) + np.array(b) * q; P[:, 1] -= drop * 4 * (q * (1 - q))[:, 0]; P = back(P * (s, 1, 1)); T = norm(np.gradient(P, axis=0)); n = np.array(out, float) * (s, 1, 1); n = norm(n - T * (T @ n)[:, None]); rail(m, P, blade, np.cross(n, T), n, c, CLOTH, k=np.interp(q[:, 0], [0, .15, .6, .85, 1], [t0, .95, 1, .7, .12]) * w); return P
        for k in range(5): z = .300 - .026 * k; a, b = (.050 - .002 * k, .012 + .003 * k, .090), (-.004 + .005 * k, .006 + .0035 * k, z); feather(a, b, .023, BLACK if k else '#1f2326'); u = np.array(b) - a; u /= np.linalg.norm(u); feather(np.array(b) - u * .017 + (.0018, .001, 0), np.array(b) + u * .001, .012, WHITE, t0=.25)          # five long black feathers, each tipped with white
        for k in range(4): a, b = (.058 - .003 * k, -.004 + .013 * k, .060), (.040 - .008 * k, .002 + .012 * k, .178 - .006 * k); feather(np.array(a), np.array(b) + (0, 0, .007), .036, WHITE); feather(np.array(a) + (.0022, .0008, 0), b, .031, rgb(GREY) * (.90 + .04 * k))          # over the roots of them the last of the grey, edged with white
        for r_, (z0, z1, n) in enumerate(((.040, .112, 5), (-.004, .072, 5), (-.050, .030, 5))):          # and the small feathers over those, each row lapping the next
            for i in range(n):
                y = -.030 + (i + .5 * (r_ % 2)) * .0190; t = np.linspace(0, 1, 7); P = onto(wing, back(np.stack([t * 0 + .076, y + .004 * t, z0 + (z1 - z0) * t], 1) * (s, 1, 1)), 10); n_ = N(P); P = P + n_ * (-.0030 + .0060 * t[:, None] ** .7); T = norm(np.gradient(P, axis=0)); rail(m, P, blade, np.cross(n_, T), n_, rgb(GREY) * rng.uniform(.95, 1.10), CLOTH, k=np.array([.6, .9, 1, 1, .96, .78, .25]) * .026)
    for k in (-2, 2, -1, 1, 0): q = np.linspace(0, 1, 5); P = back(np.stack([k * (.006 + .010 * q), -.006 - .0015 * abs(k) - .006 * q, .150 + (.092 - .004 * abs(k)) * q], 1)); T = norm(np.gradient(P, axis=0)); n = norm(np.cross(T, (1, 0, 0))); n *= np.sign(n[:, 1:2]); rail(m, P, [(-.012, 0), (0, -.002), (.012, 0), (0, .003)], (1, 0, 0), n, rgb(WHITE) * (1 - .04 * abs(k)), CLOTH, k=[.7, 1, 1.05, 1.0, .45])          # tail
    bill(m, (0, .304, -.158))
    for s in (-1, 1):
        gulleye(m, (s * .0302, .315, -.1355), s)
        m.tube([(s * .028, .140, .032), (s * .029, .100, .027)], [.017, .0085], WHITE, CLOTH, 9, solid=False)
        sweep(m, [(s * .028, .125, .030), (s * .030, .068, .024), (s * .0302, .058, .020), (s * .031, .006, .008)], [.0060, .0044, .0060, .0050], '#dba08a', seg=7)
        T = [(s * .031 + math.sin(a) * .046, .004, .010 - math.cos(a) * .050) for a in (-.52, 0, .52)]
        for t in T: sweep(m, [(s * .031, .006, .010), t], [.0046, .0026], '#dba08a', seg=5); d = norm(np.array(t) - (s * .031, .004, .010)); m.tube([np.array(t), np.array(t) + d * .007 - (0, .002, 0)], [.0024, .0006], '#3a2d28', PLAIN, 4, solid=False)
        sweep(m, [(s * .031, .010, .012), (s * .031, .004, .026)], [.0034, .0016], '#dba08a', seg=5)
        for a, b in zip(T, T[1:]): c = (np.array(a) + b) / 2 * .90 + np.array([s * .031, .004, .010]) * .10; m.tris([[(s * .031, .0055, .010), q, p] for p, q in ((a, c), (c, b))], [[(0, 1, 0)] * 3] * 2, '#cf917c', PLAIN); m.tris([[(s * .031, .0050, .010), p, q] for p, q in ((a, c), (c, b))], [[(0, -1, 0)] * 3] * 2, '#cf917c', PLAIN)
@part
def cork(m):                   # a net float on the ferry rope, z along it: rounds of cork threaded on it and seized either end, one painted
    rng = np.random.default_rng(12)
    for i, (z, r) in enumerate(((-.0485, .062), (-.0165, .073), (.0165, .075), (.0485, .063))):
        c = rgb('#b0543f') * .9 if i == 1 else rgb(('#a9794c', '#b58454', '#a37246', '#ae7d4e')[i]) * rng.uniform(.92, 1.06); w = .0158; P = [(.012, -w), (r - .007, -w), (r, -w + .0075), (r, w - .0075), (r - .007, w), (.012, w)]; j = len(m.P)
        with m.at((0, 0, z), pitch=90): turn(m, P, '#ffffff', 15, PLAIN, crease=60)
        for k in range(j, len(m.P)):
            q = m.P[k]; a = np.arctan2(q[..., 1], q[..., 0]); m.C[k] = c * (.86 + .30 * noise(np.stack([a * 3, q[..., 2] * 60, a * 0 + i], -1)))[..., None] * np.where(np.hypot(q[..., 0], q[..., 1]) < .03, .7, 1)[..., None]
        for _ in range(4):                                    # the pits in it
            a, y = rng.uniform(0, 6.28), rng.uniform(-w + .006, w - .010); e = rng.uniform(.0018, .0042); u = lambda b, y: np.array([(r + .0007) * math.cos(b), (r + .0007) * math.sin(b), z + y]); n = np.array([math.cos(a), math.sin(a), 0]); m.tris([[u(a - e / r, y), u(a + e / r, y + e * .3), u(a, y + e * 1.3)], [u(a - e / r, y), u(a + e / r, y + e * .3), u(a + .3 * e / r, y - e * .6)]], np.broadcast_to(n, (2, 3, 3)), c * .45, PLAIN, solid=False)
    for s in (-1, 1):                                         # turns of twine round the rope, that keep them from sliding
        with m.at((0, 0, 0), pitch=90): turn(m, [(.0165, s * .0640), (.0225, s * .0655), (.0245, s * .0690), (.0215, s * .0722), (.0245, s * .0755), (.0215, s * .0790), (.0235, s * .0825), (.0165, s * .0860)], '#7a6748', 10, CLOTH, crease=30)
@part
def gull_wing(m):              # hinged at the origin, reaching +x
    bend = lambda x: (.030 * np.sin(x * 4.2), -.045 * np.sin(np.clip(x / .26, 0, 1) * 2.2) + .30 * np.clip(x - .24, 0, 1) ** 1.2)              # height, and how far back the leading edge has gone
    ln = lambda u, v: (lambda x: np.stack([x, bend(x)[0] + .014 * np.sin(v * 3.14) * (1 - u), bend(x)[1] - .012 + v * (.150 - .060 * u)], -1))(u * .60)
    col = lambda V: np.where(V[..., :1] > .52, rgb('#2f3438'), rgb('#aeb8bd')); m.grid(ln, 14, 6, col, CLOTH, True); m.grid(lambda u, v: ln(u, v) - np.stack([u * 0, u * 0 + .006, u * 0], -1), 14, 3, '#f2efe6', CLOTH, True)
    for i in range(19):                                       # flight feathers, long and black at the tip
        x = .04 + .56 * (i / 18); y, z = bend(np.array(x)); out = np.clip((i - 9) / 9, 0, 1); L = .115 + .16 * out ** 1.1; a = 1.02 * out; z = z + .085 - .04 * out; w = .038 - .008 * out
        m.grid(lambda u, v, x=x, y=y, z=z, a=a, L=L, w=w, i=i: np.stack([x + np.sin(a) * L * v + (u - .5) * w * np.cos(a) * (1 - .5 * v ** 3), y - .002 * (i % 2) - .010 * v * v + v * 0, z + np.cos(a) * L * v - (u - .5) * w * np.sin(a) * (1 - .5 * v ** 3)], -1), 2, 4, lambda V, i=i: np.where((V[..., :1] > .585) , rgb('#24282b'), np.where(V[..., :1] > .50, rgb('#5d676d'), rgb('#dfe2df') if i % 2 else rgb('#cfd5d5'))), CLOTH, True)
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


import small
for f in small.ALL + small.BITS: part(f)
FINE |= {f.__name__ for f in small.ALL}; SOLID += [f.__name__ for f in small.ALL]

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
    from thin import fewer                                    # the engine makes none of its own for a thing with bones, and the hands are always there
    for n in {'glove', 'arm'} & set(res):
        d = res[n]; I, P = d['i'].reshape(-1).astype(np.uint32), d['p'].astype(np.float32).copy(); A = np.concatenate([d['n'], d['c'], d['sky'][:, None], d['bounce'][:, None]], 1).astype(np.float32).copy(); W = np.array([.0010] * 3 + [.0035] * 3 + [.002] * 2); lods = []
        for e in (.00012, .0003, .0007, .0016, .004, .010):
            i = fewer(lods[-1][1].astype(np.uint32) if lods else I, P, A, W, e)
            if len(i) < .8 * (len(lods[-1][1]) if lods else len(I)): lods.append((e * 2, i))
        d['lods'] = lods; print(n, len(I) // 3, [(e, len(i) // 3) for e, i in lods])
    q = np.arange(90) + .5; a, y = q * math.pi * (3 - math.sqrt(5)), 1 - 2 * q / 90; r = np.sqrt(1 - y * y); D = np.stack([r * np.cos(a), y, r * np.sin(a)], 1)          # the outermost points each way: what a thing rolls and rests on
    hard = lambda n: res[n]['p'][res[n]['p'][:, 1] > -.67]; hulls = {n: np.unique(hard(n)[(hard(n) @ D.T).argmax(0)].round(4), axis=0).tolist() for n in SOLID if n in res}          # not the weed under the buoy
    write(sys.argv[1], res, dict(glove=sculpted.binds(), hulls=hulls)); print(len(res), 'parts', sum(len(d['i']) for d in res.values()), 'tris')
