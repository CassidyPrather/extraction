"""A sculpted leather work glove for the right hand, in one skin over fifteen bones and fourteen half-bones.
Hand frame: fingers along -z, thumb up (+y), palm facing -x. Must agree with game/hand.gd."""
import math
import numpy as np
from kit import *
from sculpt import *

FING = [(.033, .000, 1.00), (.011, -.004, 1.10), (-.011, -.002, 1.02), (-.031, .004, .82)]; LEN = (.040, .025, .019)
RAD = (.0118, .0108, .0101, .0090)                            # at the knuckle, the two joints and the tip
LEATHER, PATCH, THREAD, BRASS = '#ad7f52', '#8c5630', '#eadfbe', '#c9973f'
CURL, FAN, THUMB = .24, .125, .15                             # the pose it is sculpted in: half open, fingers apart

def T(x=0, y=0, z=0): M = np.eye(4); M[:3, 3] = (x, y, z); return M
def Rx(a): c, s = math.cos(a), math.sin(a); M = np.eye(4); M[1:3, 1:3] = [[c, -s], [s, c]]; return M
def Ry(a): c, s = math.cos(a), math.sin(a); M = np.eye(4); M[0, 0] = M[2, 2] = c; M[0, 2] = s; M[2, 0] = -s; return M
def half(A, B):                                               # B's place, turned half way from A to B
    R = A[:3, :3].T @ B[:3, :3]; a = math.acos(np.clip((np.trace(R) - 1) / 2, -1, 1)); M = B.copy()
    if a > 1e-6: k = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / (2 * math.sin(a)); K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]]); M[:3, :3] = A[:3, :3] @ (np.eye(3) + math.sin(a / 2) * K + (1 - math.cos(a / 2)) * K @ K)
    return M
def chains():
    out = []
    for f, (y, z, s) in enumerate(FING):
        a = T(0, y, -.044 + z) @ Ry(.08 + CURL * 1.5) @ Rx((1.5 - f) * FAN); b = a @ T(z=-LEN[0] * s) @ Ry(.12 + CURL * 1.75); out.append([a, b, b @ T(z=-LEN[1] * s) @ Ry(.08 + CURL * 1.15)])
    a = T(-.012, .034, .012) @ Ry(.42 + .62 * THUMB) @ Rx(.55 - 1.20 * THUMB); out.append([a, a @ T(z=-.036) @ Ry(.15 + .62 * THUMB) @ Rx(-.05 - .35 * THUMB)]); return out
CH = chains()
HALF = [[half(np.eye(4) if j == 0 else c[j - 1], c[j]) for j in range(len(c))] for c in CH]
TIP = [(c[-1] @ [0, 0, -(LEN[2] * FING[f][2] if f < 4 else .021), 1])[:3] for f, c in enumerate(CH)]
WIDE = [[.016, .0085, .0075]] * 4 + [[.018, .0095]]           # how far either side of a joint the leather gives

def finger(p, f):
    k = .90 if f == 3 else 1.0; o = [c[:3, 3] for c in CH[f]]
    if f == 4: return smin(cone(p, o[0], o[1], .0152, .0128), cone(p, o[1], TIP[4], .0126, .0105), .003)
    d = smin(cone(p, o[0], o[1], RAD[0] * k, RAD[1] * k), cone(p, o[1], o[2], RAD[1] * k * 1.02, RAD[2] * k), .003); return smin(d, cone(p, o[2], TIP[f], RAD[2] * k * 1.01, RAD[3] * k), .003)
def palm(p):
    d = np.full(len(p), 1.0)
    for f, (y, z, s) in enumerate(FING): k = .92 if f == 3 else 1.0; d = smin(d, cone(p, (.001, y * .42, .052), (.0015, y * .97, -.040 + z), .0165, .0128 * k), .014)
    d = smin(d, cone(p, (-.007, .014, .044), (-.011, .032, .010), .0150, .0155), .016)            # the ball of the thumb
    d = smin(d, cone(p, (-.006, -.020, .040), (-.005, -.029, -.012), .0135, .0125), .014)         # and the heel
    for y in (-.011, .011): d = smin(d, cone(p, (0, y, .040), (0, y * .8, .078), .0175, .0130), .014)
    return smax(d, -egg(p, (-.030, -.002, .004), np.array([.0165, .020, .030])), .012)            # hollow of the palm
def hand(p):
    b = palm(p); d = np.full(len(p), 1.0)
    for f in range(4): d = np.minimum(d, smin(b, finger(p, f), .011))
    return smin(d, finger(p, 4), .017)
def creased(p):                                               # what bending has done to the leather
    d = hand(p); D = np.stack([finger(p, f) for f in range(5)]); own = D.argmin(0); near = D.min(0) < .006; w = np.zeros(len(p))
    for f in range(5):
        for j, H in enumerate(HALF[f]):
            q = (p - H[:3, 3]) @ H[:3, :3]; s = q[:, 2]; back = np.clip(q[:, 0] / .006, 0, 1); front = np.clip(-q[:, 0] / .004, 0, 1); on = near & (own == f)
            w += on * (back * .00042 * np.cos(s * 6.2832 / .0041 + .5 * np.sin(q[:, 1] * 420 + f)) * np.exp(-(s / .0068) ** 2) + front * (.0010 * np.exp(-(s / .0011) ** 2) + .0005 * np.exp(-((s - .0045) / .0010) ** 2)) * (1 if j else .5))
    r = p[:, 2] - .022 + .12 * np.abs(p[:, 1]); w += (p[:, 0] < 0) * .0008 * (np.exp(-((p[:, 2] + .012 - p[:, 1] * .45) / .0014) ** 2) + np.exp(-((p[:, 1] - .010 - 9 * (p[:, 2] - .012) ** 2) / .0014) ** 2) * (np.abs(p[:, 2]) < .035)) * np.clip((.040 - np.abs(p[:, 1])) / .01, 0, 1)
    lump = (fbm(p * 95, 2) - .5) * .0011 + (fbm(p * 30 + 7, 2) - .5) * .0016; return d + w + lump

def weights(p):
    """(n,4) bones and weights. Bones: 0 palm, then for each finger: half, whole, half, whole ..."""
    D = np.stack([finger(p, f) for f in range(5)], 1); W = np.exp(-(D - D.min(1, keepdims=True)) / .0016); W /= W.sum(1, keepdims=True); nb = 1 + sum(2 * len(c) for c in CH); B = np.zeros((len(p), nb)); o = 1; R = np.arange(len(p))
    for f in range(5):
        t = np.zeros(len(p))
        for j, H in enumerate(HALF[f]): s = -((p - H[:3, 3]) @ H[:3, 2]); b = WIDE[f][j]; q = np.clip((s + b) / (2 * b), 0, 1); t += np.where(q < .5, q, q) * 2
        if f == 4: side = np.clip((D[:, 4] - .004) / .012, 0, 1); t = t * (1 - side)              # the thumb only pulls on what is near it
        i = np.minimum(np.floor(t).astype(int), 2 * len(CH[f]) - 1); fr = t - i; K = np.r_[0, np.arange(o, o + 2 * len(CH[f]))]; np.add.at(B, (R, K[i]), W[:, f] * (1 - fr)); np.add.at(B, (R, K[i + 1]), W[:, f] * fr); o += 2 * len(CH[f])
    B[p[:, 2] > .038] = np.eye(nb)[0]; k = np.argsort(-B, 1)[:, :4]; w = np.take_along_axis(B, k, 1); return k, w / w.sum(1, keepdims=True)
def binds():
    M = [np.eye(4)]
    for c, h in zip(CH, HALF):
        for a, b in zip(h, c): M += [a, b]
    return [np.linalg.inv(x)[:3].T.reshape(-1).tolist() for x in M]                                  # columns x, y, z, origin


def build(m):
    INP = lambda p: (np.abs(p[:, 1] + .001) / .040) ** 4 + (np.abs(p[:, 2] - .001) / .037) ** 4
    def cap(p):                                               # past the last seam of a finger, and on which side
        s = np.full(len(p), -1.0); D = np.stack([finger(p, f) for f in range(5)], 1).argmin(1)
        for f in range(5): L = CH[f][-1]; s = np.where(D == f, -((p - L[:3, 3]) @ L[:3, 2]) - (.0065 if f < 4 else .009), s)
        return s
    def paint(p, n):
        c = np.broadcast_to(rgb(LEATHER), p.shape).copy(); pat = ((INP(p) < 1) & (n[:, 0] < -.15)) | (cap(p) > 0); c[pat] = rgb(PATCH)
        d = hand(p + n * .0); w = creased(p) - d; c *= np.clip(1 - w * 320, .55, 1.12)[:, None]                          # dark in the creases
        rub = np.clip((palm(p + n * .010) - .0085) * 0, 0, 1); k = np.zeros(len(p))
        for f in range(5):
            for H in HALF[f][:2]: q = (p - H[:3, 3]) @ H[:3, :3]; k = np.maximum(k, np.exp(-((q[:, 2] / .007) ** 2 + (q[:, 1] / .007) ** 2)) * (q[:, 0] > .004))
        c = c * (1 + .28 * k[:, None]) + .035 * k[:, None]; return c * (.90 + .24 * fbm(p * 60 + 3, 2))[:, None]            # worn pale over the knuckles
    sculpt(m, hand, (-.085, -.062, -.150), (.034, .100, .088), .0018, paint, CLOTH, creased)
    N = lambda q: (lambda g: g / np.linalg.norm(g, axis=1, keepdims=True))(slope(hand, q))
    def drape(y, z, s):                                       # drop points onto the back (s 1) or the palm (s -1)
        y, z = np.broadcast_arrays(np.asarray(y, float), np.asarray(z, float)); x = np.full(y.shape, .05 * s)
        for _ in range(60): x = x - s * np.clip(hand(np.stack([x, y, z], -1)), 0, .01) * .8
        return np.stack([x, y, z], -1)
    for y0, y1, z0 in ((.022, .0145, -.030), (.000, .000, -.034), (-.021, -.0135, -.030)):          # three raised seams down the back
        t = np.linspace(0, 1, 40); q = drape(y0 + (y1 - y0) * t, z0 + (.040 - z0) * t, 1); m.tube(q + N(q) * .0002, .0011 * np.sin(np.pi * np.clip(t * 1.02 + .02, 0, 1)) ** .3, '#a8763e', CLOTH, 7, solid=False)
        for o in (-.0021, .0021): stitches(m, q + [0, o, 0] + N(q) * .0001, THREAD, lift=N)
    a = np.linspace(0, 2 * np.pi, 121); s4 = lambda v: np.sign(v) * np.abs(v) ** .5
    q = drape(-.001 + .0385 * s4(np.cos(a)), .001 + .0355 * s4(np.sin(a)), -1); keep = (N(q)[:, 0] < -.18) & (q[:, 0] < -.002); run = []
    for p_, k in zip(q, keep):
        if k: run.append(p_)
        elif len(run) > 3: stitches(m, run, THREAD, lift=N); run = []
        else: run = []
    if len(run) > 3: stitches(m, run, THREAD, lift=N)
    for f in range(5):                                        # caps sewn over the fingertips
        L = CH[f][-1]; z = -(.0065 if f < 4 else .009); g = np.linspace(0, 2 * np.pi, 41); r = .0125; c = np.stack([r * np.cos(g), r * np.sin(g), g * 0 + z], 1) @ L[:3, :3].T + L[:3, 3]; F = lambda p, f=f: finger(p, f); c = onto(F, c, 12); keep = F(c) - hand(c) < .0006; m.tube(c, .00065, '#6d4022', CLOTH, 5, solid=False); stitches(m, c + (c - L[:3, 3] - L[:3, 2] * z) * .02 + L[:3, 2] * .0016, THREAD, lift=N)
        if f < 4:                                             # and a side seam up each finger
            P = []
            for c0, c1 in ((CH[f][0], CH[f][1][:3, 3]), (CH[f][1], CH[f][2][:3, 3]), (CH[f][2], TIP[f])): P += [c0[:3, 3] * (1 - t) + c1 * t + c0[:3, 1] * .014 for t in ((.55, .8) if c0 is CH[f][0] else (.1, .4, .7, .95) if c0 is CH[f][1] else (.12, .3))]
            P = np.array(P); P = np.stack([np.interp(np.linspace(0, len(P) - 1, 26), np.arange(len(P)), P[:, i]) for i in range(3)], 1); m.tube(onto(F, P, 8), .0006, '#9a6a38', CLOTH, 5, solid=False)
    # the cuff: a short gauntlet, bound at the edge, with a strap at the wrist
    rx, ry = (lambda z: np.interp(z, [.046, .058, .075, .100, .112], [.0262, .0250, .0275, .0350, .0375])), (lambda z: np.interp(z, [.046, .058, .075, .100, .112], [.0362, .0345, .0360, .0430, .0450]))
    def tubeform(z0, z1, off, wr=0.0):
        def f(u, v): z = z0 + (z1 - z0) * v; a = u * 6.28318; k = 1 + wr * np.sin(a * 5 + 2 * np.sin(a) + v * 2) * np.sin(v * 3.1416); return np.stack([np.cos(a) * (rx(z) + off) * k, np.sin(a) * (ry(z) + off) * k, z], -1)
        return f
    once(m, tubeform(.046, .112, .0016, .022), 48, 14, lambda V: rgb(PATCH) * (.86 + .3 * fbm(V.reshape(-1, 3) * 50, 2)).reshape(*V.shape[:-1], 1), CLOTH)
    once(m, tubeform(.060, .112, -.0008, .022), 48, 5, '#5a3820', CLOTH, inward=True)
    rim = lambda z, o: tubeform(z, z + 1e-6, o)(np.linspace(0, 1, 61), np.zeros(61)); m.tube(rim(.112, .0004), .0024, '#6d4022', CLOTH, 8, solid=False); m.tube(rim(.0465, .0010), .0016, '#6d4022', CLOTH, 7, solid=False)
    out = lambda q: (lambda g: g / np.linalg.norm(g, axis=1, keepdims=True))(q * (1, .6, 0))
    for z in (.1062, .1034): stitches(m, rim(z, .0019), THREAD, lift=out)
    ang = np.linspace(-.3, 5.98, 56); st = np.stack([np.cos(ang) * (rx(.060) + .0034), np.sin(ang) * (ry(.060) + .0034), .0605 + ang * 0], 1); ribbon(m, st, .0125, .0020, '#6d4022', CLOTH, (0, 0, 1))
    for o in (-.0046, .0046): stitches(m, st[2:-2] * (1.03, 1.025, 1) + [0, 0, o], THREAD, every=.0042, lift=out)
    X = rx(.060) + .0062                                      # the buckle, on the back of the wrist
    P = np.array([(X, y, .0605 + z) for y, z in ((-.0085, -.0088), (.0085, -.0088), (.0085, .0088), (-.0085, .0088), (-.0085, -.0088))]); P = np.concatenate([np.linspace(P[i], P[i + 1], 6)[:-1] for i in range(4)] + [P[:1]]); m.tube(P, .0011, BRASS, METAL, 8, solid=False); m.tube([(X - .001, 0 - .0088, .0605), (X + .0006, .0000, .0605), (X, .0088, .0605)], .0009, BRASS, METAL, 7, solid=False)
    tail = np.stack([np.full(12, X + .0008) - np.linspace(0, .010, 12) ** 2 * 60, np.linspace(-.006, .024, 12), np.full(12, .0608)], 1); ribbon(m, tail, .0108, .0018, '#7a4828', CLOTH, (0, 0, 1)); [m.ball(.0009, '#2c1b10', PLAIN, tuple(tail[i] + [.0009, 0, 0]), seg=6, rings=4, solid=False) for i in (5, 7, 9)]
    # a jersey sleeve, bunched where it goes into the glove
    sleeve = lambda u, v, o=0.0: wool(u, .094 + .125 * v, lambda z: (np.interp(z, [.094, .125, .219], [.028, .034, .044]), np.interp(z, [.094, .125, .219], [.034, .039, .047])), lambda z: .0030 * np.clip((.205 - z) / .05, 0, 1), o)
    knit(m, sleeve, 96, 44)
    U = np.linspace(0, 1, 57); r = sleeve(U, np.ones(57)); mid = r.mean(0) * (1, 1, 0)         # a ribbed hem, turned back, and the lining going away into the dark
    hem = lambda k, z: mid + (r - mid) * k * (1, 1, 0) + np.stack([0 * U, 0 * U, z + 0 * U], 1)
    prof = [(1.0, .213), (1.055, .2125), (1.085, .217), (1.09, .226), (1.075, .2335), (1.03, .2365), (.975, .234), (.945, .228), (.93, .216), (.90, .196), (.84, .176), (.70, .160), (.02, .152)]
    rows = np.stack([hem(k * (1 + (.012 * np.sin(U * 6.28318 * 42)[:, None] if 1 <= q <= 6 else 0)), z) for q, (k, z) in enumerate(prof)]); tint = [.80, .86, .95, 1.0, 1.0, .92, .74, .52, .36, .22, .13, .07, .04]
    m.grid(lambda u, v: rows[np.clip(np.rint(v * (len(prof) - 1)).astype(int), 0, len(prof) - 1), np.clip(np.rint(u * 56).astype(int), 0, 56)], 56, len(prof) - 1, lambda V: rgb('#466476') * np.repeat(np.asarray(tint)[None, :], V.shape[0], 0)[..., None] if V.shape[1] == len(prof) else rgb('#466476') * np.repeat(np.asarray(tint)[:, None], V.shape[1], 1)[..., None], CLOTH, True, solid=False)


def wool(u, z, r, deep, o=0.0):
    """A knitted sleeve round the z axis: slack rolls that run slantwise round it and die out, deep(z) metres high; o lifts a thread off it."""
    a = u * 2 * np.pi; h = 0
    for k, (n, turn, ph, w) in enumerate(((118, .9, 0, 1), (83, -1.2, 2.1, .8), (171, .5, 4.0, .45))):          # each a roll that is there on one side and gone on the other
        s = np.sin(z * n + turn * np.sin(a + ph) + .6 * np.sin(2 * a - ph)); h = h + w * (1 - np.abs(s)) ** 1.6 * np.clip(.5 + .75 * np.sin(a * (1 + k % 2) + ph + z * 23), 0, 1)
    h = h * deep(z) + .0009 * np.sin(a * 3 + z * 40) + o; x, y = r(z); return np.stack([np.cos(a) * (x + h), np.sin(a) * (y + h), z + 0 * a], -1)
def once(m, *a, inward=False, **o):
    """A grid seen from one side alone: from outside the arm, or from within it."""
    j = len(m.P); m.grid(*a, solid=False, **o)
    for i in range(j, len(m.P)):
        p = m.P[i]; mid = p.reshape(-1, 3).mean(0) * (1, 1, 0); r = (p - mid) * (1, 1, 0)
        if ((r * m.N[i]).sum() < 0) != inward:
            for l in 'PNCSG':
                q = getattr(m, l)[i]
                if getattr(q, 'ndim', 0) > 1 and q.shape[1] == 3: getattr(m, l)[i] = q[:, ::-1] * (-1 if l == 'N' else 1)


def knit(m, f, nu, nv, c='#3d5a6b'):
    """One even colour, darker down between the rolls and rubbed on top of them, and a seam along the underside."""
    U, V = np.meshgrid(np.linspace(0, 1, nu + 1), np.linspace(0, 1, nv + 1), indexing='ij'); P = f(U, V); R = np.hypot(P[..., 0] - P[:-1, :, 0].mean(0), P[..., 1] - P[:-1, :, 1].mean(0)); wide = lambda A, n: sum(np.roll(A, k, 1) for k in range(-n, n + 1)) / (2 * n + 1); D = np.clip((R - wide(R, 4)) / .0016, -1, 1); D[:, :4] = 0; D[:, -4:] = 0
    once(m, f, nu, nv, lambda W: rgb(c) * (1 + .30 * (D if W.shape[:2] == D.shape else D.T))[..., None], CLOTH, sway=lambda u, v: 1 + u)
    v = np.linspace(0, 1, nv * 3); s = f(v * 0 + .30, v, .0004); m.tube(s, .0011, '#2f4757', CLOTH, 6, solid=False)

def arm(m):
    """The rest of the sleeve, for a desk, where the arm has to leave the picture. In a headset it isn't there."""
    def f(u, v, o=0.0): P = wool(u, .196 + .62 * v, lambda z: (np.interp((z - .196) / .62, [0, .06, .4, 1], [.045, .051, .060, .070]), np.interp((z - .196) / .62, [0, .06, .4, 1], [.047, .0535, .063, .074])), lambda z: .0036 * (.35 + np.exp(-((z - .44) / .10) ** 2) + np.exp(-((z - .24) / .03) ** 2)), o); return P + np.stack([.10 * v ** 1.6, -.12 * v ** 1.7, 0 * v], -1)
    knit(m, f, 96, 150)
