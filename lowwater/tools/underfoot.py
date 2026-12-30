"""What lies underfoot: the ironwork and marks let into the streets, what people dropped on the last morning, and what the last of the
water left. Each thing is f(m, rng, ...), lying on y = 0 with its origin on the ground; `strew` puts them all where they belong, by PLACES.
All of it is low, for the Herons walk here, and none of it is solid. What is set into the ground has a dark joint round it: joint at 5 mm,
iron and stone from 10, nothing within 3 mm of what it lies over, or it would flicker from across the square."""
import math
import numpy as np
from kit import *
import props as pr
from props import IRONB, IRONL, BRASS, RUST, MUD, curve, mix, tint

TAU = 2 * math.pi
JOINT = '#14120f'
SHADED = 'tilefall', 'toyboat', 'drawer', 'lostboot', 'snapped', 'mooring', 'fallenshutter', 'flatbox', 'hoop'
BROWNW = '#57492c'                       # weed a week out of the water


# ---- how the ground lies ----
class Land:
    """The ground as ground() in town.py draws it: its net of metre squares, each cut along the same diagonal, with the same small lumps in it."""
    def __init__(s, lies):
        X, Z = np.meshgrid(np.arange(-60, 60.), np.arange(-62, 54.), indexing='ij'); q = np.stack([X, X * 0, Z], -1) * .5
        sm = lambda a, b, x: (lambda t: t * t * (3 - 2 * t))(np.clip((x - a) / (b - a), 0, 1))
        flat = 1 - (np.abs(X - 14.2) < 3.5) * (1 - np.minimum(sm(1, 3, np.abs(Z + 24)), sm(1, 3, np.abs(Z - 35))))
        s.H = lies(X, Z) + np.where((Z < 52) & (Z > -60), (fbm(q) - .5) * .07 * sm(8, 13, np.hypot(X - 2, Z - 1)) * sm(0, 2, np.abs(Z - 15)) * flat, 0)
    def __call__(s, x, z):
        x, z = np.asarray(x, float) + 60, np.asarray(z, float) + 62; i, j = np.floor(x).astype(int), np.floor(z).astype(int); u, v = x - i, z - j; H = s.H
        return H[i, j] + np.where(u >= v, (H[i + 1, j] - H[i, j]) * u + (H[i + 1, j + 1] - H[i + 1, j]) * v, (H[i, j + 1] - H[i, j]) * v + (H[i + 1, j + 1] - H[i, j + 1]) * u)


def put(m, land, f, x, z, yaw=0., seed=0, y=None, **k):
    """Stand f at (x, z), leaned with the ground there and then let down onto it corner by corner. y: it lies on something else, level, that high."""
    j = len(m.P); e = .35; a = math.radians(yaw)
    y0, gx, gz = (y, 0., 0.) if y is not None else (float(land(x, z)), float(land(x + e, z) - land(x - e, z)) / (2 * e), float(land(x, z + e) - land(x, z - e)) / (2 * e))
    n = norm(np.array([-gx, 1., -gz])); side = norm(np.cross(n, (math.sin(a), 0, math.cos(a)))); solid, m.solid = m.solid, False
    m.stack.append((np.stack([side, n, np.cross(side, n)], 1), np.array([x, y0, z])))
    with m.tag(f.__name__): f(m, np.random.default_rng(seed), **k)
    m.stack.pop(); m.solid = solid
    if y is None:
        m.refine(j, lambda kind: None if kind in (WEED, LAID) else .52)
        m.warp(lambda p: p + np.stack([p[:, 0] * 0, land(p[:, 0], p[:, 2]) - (y0 + gx * (p[:, 0] - x) + gz * (p[:, 2] - z)), p[:, 0] * 0], 1), j)
    for i in range(j, len(m.P)):                              # what is well under the street nobody will ever see
        q = m.P[i]; keep = (q[..., 1] - (land(q[..., 0], q[..., 2]) if y is None else y)).max(1) > -.006
        if not keep.all():
            for l in 'PNCKSG': getattr(m, l)[i] = getattr(m, l)[i][keep]
    if f.__name__ in SHADED:                                  # lite() in town.py keeps what is small out of the sun's way, and without its shadow a thing doesn't lie on the street but over it
        for i in range(j, len(m.P)):
            q = m.P[i]
            if len(q) and m.K[i][0] != WEED and .003 < (a := np.linalg.norm(np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]), axis=1).sum() / 2) < .16 and np.ptp(q[..., 1]) > .016 and m.K[i][0] != PLAIN: m.proxy.append((len(m.P) - 1, [q - n * .003 - m.N[i] * .005, *(getattr(m, l)[i].copy() for l in 'NCKSG')]))


# ---- helpers ----
def lift(m, j, by):
    """Move everything since piece j up, in the frame we are in."""
    R, t = m.stack[-1]
    for i in range(j, len(m.P)): m.P[i] = m.P[i] + R @ np.array([0, by, 0])

def rest(m, j, sink=.002):
    """Let down what has been drawn since piece j until its lowest point is just in the ground. Call it in the thing's own frame."""
    lift(m, j, -min(pr.local(m, i)[..., 1].min() for i in range(j, len(m.P)) if len(m.P[i])) - sink)

def up(m, i=-1):
    """Turn the last sheet face up."""
    s = np.sign((m.N[i] @ m.stack[-1][0][:, 1]).sum(1)); s[s == 0] = 1; m.N[i] = m.N[i] * s[:, None, None]

def sheet(m, V, c, kind, crease=50):
    """A surface through V[along][across], seen from above."""
    pr.skin(m, V, c, kind, crease); up(m)

def flat(m, pts, y, c, kind=PLAIN):
    """A convex plate, seen from above."""
    p = np.asarray(pts, float); q = np.column_stack([p[:, 0], p[:, 0] * 0 + y, p[:, 1]]); T = np.array([[q[0], q[i], q[i + 1]] for i in range(1, len(q) - 1)]); m.tris(T, np.tile((0., 1., 0.), (len(T), 3, 1)), c, kind)

def slab(m, w, d, r, prof, c, kind=METAL, n=1, fill=True, crease=40):
    """A plate w by d lying face up; prof: (in from its edge, how high), from the outside in."""
    with m.at(pitch=-90): V = [pr.rrect(w - 2 * a, d - 2 * a, max(r - a, .0006), h, n) for a, h in prof]; pr.skin(m, V + [V[-1] * (0, 0, 1)] * fill, c, kind, crease)

def joint(m, w, d, r=.004, wide=.016):
    """The dark all round a thing w by d that is let into the ground, and the dirt in it, ragged where it meets the paving."""
    n = [max(1, round((q - 2 * r) / .16)) for q in (w, d)]; P, N = [], []
    for k, (cx, cz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))):
        a = math.radians(90 * k); c = np.array([cx * (w / 2 - r), cz * (d / 2 - r)]); e = np.array([[math.cos(a + t), math.sin(a + t)] for t in ((0, math.pi / 2) if r < .03 else (0, math.pi / 4, math.pi / 2))]); P += list(c + e * r); N += list(e); o = np.array(((-1, 1), (-1, -1), (1, -1), (1, 1))[k]) * (w / 2 - r, d / 2 - r); j = n[k % 2]
        P += [(P[-1] + (o + e[-1] * r - P[-1]) * i / j) for i in range(1, j)]; N += [e[-1]] * (j - 1)
    P, N = np.array(P + P[:1]), np.array(N + N[:1]); R, t = m.stack[-1]; g = noise((np.column_stack([P[:, 0], P[:, 0] * 0, P[:, 1]]) @ R.T + t) * 13); q = lambda o, y: np.column_stack([P[:, 0] + N[:, 0] * o, P[:, 0] * 0 + y, P[:, 1] + N[:, 1] * o])
    V = np.array([q(-.007, .0040), q(.0022, .0040), q(.0045, .0066), q(.0080 + wide * .3 * g, .0046), q(.0110 + wide * 1.3 * np.clip(g - .2, 0, 1), -.0012)]); mud = rgb('#8a7c5d')          # a black line, and then dirt, up to the brim: a dark slope all the way out looks like the side of a thing that stands on the street
    pr.skin(m, V, '#ffffff', PLAIN, 80); up(m); k = np.repeat(np.array([[0, 1, 2, 3], [1, 2, 3, 4]]).T, 2 * (len(P) - 1), 0); T = pr.local(m, -1); m.C[-1] = mud + (rgb(JOINT) - mud) * (np.abs(T[..., 1:2] - .0040) < 1e-5); m.S[-1][:] = 1.

def foul(m, j, silt=.5, rust=.3, low=None, scale=17):
    """What years on the bottom did to iron: rust in blooms and mud in the hollows, everything below `low` full of it."""
    for i in range(j, len(m.P)):
        if not len(m.P[i]): continue
        p = m.P[i]; a, b = noise(p * scale), noise(p * scale * 2.3 + 7); h = pr.local(m, i)[..., 1]; r = np.clip((a - .5) * 3 + rust, 0, .85)[..., None]; k = np.clip((b - .5) * 2 + silt + (0 if low is None else np.where(h < low, .35, -.55)), 0, .92)[..., None]
        c = m.C[i] * (1 - r) + rgb(RUST) * (.6 + .8 * b)[..., None] * r; m.C[i] = c * (1 - k) + rgb(MUD) * (.45 + .35 * a)[..., None] * k

def ribbon(m, P, w, c, kind=WEED):
    """A flat blade lying through the points P: one strip."""
    P = np.asarray(P, float); t = norm(np.gradient(P, axis=0)); s = norm(np.column_stack([-t[:, 2], t[:, 0] * 0, t[:, 0]])) * (np.broadcast_to(w, len(P)) / 2)[:, None]; A, B = P + s, P - s
    T = np.concatenate([np.stack([A[:-1], B[:-1], B[1:]], 1), np.stack([A[:-1], B[1:], A[1:]], 1)]); return T, np.broadcast_to(np.asarray(c, float), T.shape)

def blades(m, L, kind=WEED):
    if L: T = np.concatenate([a for a, _ in L]); m.tris(T, np.tile((0., 1., 0.), (len(T), 3, 1)), np.concatenate([b for _, b in L]), kind)

def weedy(rng): t = rng.random(); return mix('#46602f', '#83913f', rng.uniform(0, .8)) * rng.uniform(.55, 1.05) if t < .55 else tint(BROWNW, rng, .6, 1.25)

def twig(m, p, a, L, rng, r=.0045):
    """A bit of stick, crooked, lying."""
    d, s = np.array([math.cos(a), 0, math.sin(a)]), np.array([-math.sin(a), 0, math.cos(a)]); k = rng.normal(0, .07 * L, 2); q = np.array([p + d * L * t + s * o for t, o in ((-.5, 0), (-.12, k[0]), (.2, k[1]), (.5, 0))]); q[:, 1] = p[1] + np.array([0, .002, .001, .004]); m.tube(q, r * np.array([1, .95, .8, .45]), tint('#6b5a43', rng, .7, 1.35), PLAIN, 4)
    if L > .22: b = q[2]; m.tube([b, b + (d * .7 + s * rng.choice([-1, 1]) * .7) * L * .30 + (0, .004, 0)], [r * .6, r * .3], '#66553f', PLAIN, 3)

def bank(m, rng, rx, rz, h, y=0., n=30, c=MUD, wide=1.7, at=(0, 0)):
    """Silt gathered round a thing that lies in it, or a patch of it on its own: thin, and ragged where it stops."""
    s = rng.uniform(0, 40)
    def f(u, v): a = u * TAU; e = np.clip(noise(np.stack([np.cos(a) * 1.7 + s, a * 0, np.sin(a) * 1.7], -1)) * 1.6 - .35, 0, 1.1) + .35 * noise(np.stack([np.cos(a) * 2.8 + s, a * 0 + 4, np.sin(a) * 2.8], -1)); q = v * (1 + (wide - 1) * e); hh = np.interp(v, [0, .45, .72, 1], [.9, 1, .5, -.35]) * h; x, z = rx * q * np.cos(a), rz * q * np.sin(a); return np.stack([at[0] + x, y + hh * (.75 + .5 * noise(np.stack([x * 30 + s, a * 0, z * 30], -1))), at[1] + z], -1)
    m.grid(f, n, 4, lambda V: rgb(c) * (.62 + .5 * noise(V * 40 + s))[..., None], PLAIN, sway=lambda u, v: u * 0 + 1.); up(m)

def shell(m, rng, L=.055):
    """One half of a mussel, its beak at the origin: blue-black outside with a worn beak, pearl inside."""
    c = tint('#2b3350', rng, .7, 1.2)
    def f(u, v): x = (v - .5) * 2; w = L * .235 * np.interp(u, [0, .08, .25, .55, .8, .93, 1], [0, .42, .74, 1, .88, .55, 0]); return np.stack([w * x + .007 * np.sin(np.pi * u), L * .20 * np.interp(u, [0, .15, .45, .8, 1], [.10, .8, 1, .6, 0]) * np.sqrt(np.maximum(1 - x * x, 0)), u * L], -1)
    m.grid(f, 6, 4, lambda V: (c * (.6 + .9 * noise(V * 170))[..., None]), PLAIN); up(m)
    P, N = m.P[-1], m.N[-1]; m.P.append(P - m.stack[-1][0] @ np.array([0, .0012, 0])); m.N.append(-N); m.C.append(np.broadcast_to(rgb('#b3aebb'), P.shape).copy())
    for l in 'KSG': getattr(m, l).append(getattr(m, l)[-1].copy())

DIGITS = {'0': [[(.25, 1), (.07, .85), (.02, .5), (.07, .15), (.25, 0), (.43, .15), (.48, .5), (.43, .85), (.25, 1)]], '1': [[(.12, .80), (.29, 1)], [(.29, 1), (.29, 0)]], '2': [[(.05, .76), (.13, .95), (.28, 1), (.44, .88), (.43, .66), (.26, .36), (.04, 0)], [(.04, 0), (.48, 0)]],
          '3': [[(.06, .87), (.22, 1), (.42, .90), (.40, .66), (.21, .54), (.43, .42), (.47, .18), (.27, 0), (.04, .11)]], '4': [[(.36, 1), (.02, .30)], [(.02, .30), (.50, .30)], [(.37, .55), (.37, 0)]], '5': [[(.44, 1), (.11, 1)], [(.11, 1), (.08, .57)], [(.08, .57), (.27, .64), (.45, .50), (.46, .20), (.27, 0), (.04, .09)]],
          '6': [[(.41, .97), (.17, .74), (.05, .36), (.14, .06), (.32, .01), (.46, .20), (.41, .44), (.24, .50), (.07, .36)]], '7': [[(.03, 1), (.48, 1)], [(.48, 1), (.20, 0)]], '8': [[(.25, .54), (.08, .70), (.11, .92), (.25, 1), (.39, .92), (.42, .70), (.25, .54), (.05, .34), (.08, .08), (.25, 0), (.42, .08), (.45, .34), (.25, .54)]], '9': [[(.44, .62), (.27, .49), (.08, .60), (.07, .86), (.25, 1), (.42, .88), (.44, .60), (.36, .22), (.20, 0)]]}
def digits(no, h, gap=.16):
    """The strokes of a number, h high, its middle at (0, 0)."""
    out, x = [], 0.
    for ch in str(no): out += [np.asarray(s, float) + (x, 0) for s in DIGITS[ch]]; x += .5 + gap
    return [((s if len(s) < 3 else curve([(*q, 0) for q in s], 3)[:, :2]) - ((x - gap) / 2, .5)) * h for s in out]


# ---- let into the ground ----
def grating(m, rng, gone=(), caught=14, twigs=2, silt=.5, L=.54, W=.36):
    """A drain in the gutter, which runs along x: a cast frame, bars across it worn by wheels, and what the last of the water brought from -x."""
    joint(m, L, W, .018); flat(m, [(-L / 2 + .02, -W / 2 + .02), (L / 2 - .02, -W / 2 + .02), (L / 2 - .02, W / 2 - .02), (-L / 2 + .02, W / 2 - .02)], .0045, JOINT); j = len(m.P); slab(m, L, W, .02, [(0, .002), (0, .0110), (.003, .0135), (.026, .0135), (.030, .0070)], IRONB, fill=False); n = 10; pitch = (L - .06) / n; X = -L / 2 + .03 + pitch * (np.arange(n) + .5); z1 = W / 2 - .026; sec = np.array([(-.0115, .0065), (-.0105, .0125), (-.0060, .0150), (.0060, .0150), (.0105, .0125), (.0115, .0065)])
    for i, x in enumerate(X):
        ends = (-z1, z1) if i not in gone else (-z1, -z1 + rng.uniform(.05, .09)); zs = np.linspace(*ends, 4 if i not in gone else 2); dip = .0016 * np.exp(-((zs / z1) / .6) ** 2) * rng.uniform(.5, 1.4); sheet(m, [np.column_stack([sec[:, 0] + x, sec[:, 1] - d * (sec[:, 1] > .01), sec[:, 0] * 0 + z]) for z, d in zip(zs, dip)], IRONL, METAL)
    flat(m, [(-L / 2 + .03, -.011), (L / 2 - .03, -.011), (L / 2 - .03, .011), (-L / 2 + .03, .011)], .0100, IRONB, METAL); foul(m, j, silt - .15, .34, .0085)
    if silt > .3: pr.silt(m, -L / 2 + .03, -z1, -L / 2 + .03 + (L - .06) * min(silt, .9), z1, rng, .0085, 'l', 6, .30, '#7d7056', y=.0060)
    B = []
    for i in range(caught):                                    # weed hangs up on the bars, most of it on the first it comes to
        x0 = -L / 2 - .04 + abs(rng.normal(0, .12)); l = rng.uniform(.10, .34); a = rng.normal(0, .5); x = np.linspace(x0, x0 + l * math.cos(a), 7); z = rng.uniform(-W * .46, W * .46) + (x - x0) * math.tan(a) * .6 + .012 * np.sin((x - x0) * 21 + i); over = .5 + .5 * np.cos((x - X[0]) / pitch * TAU); inside = np.abs(x) < L / 2 - .02
        B.append(ribbon(m, np.column_stack([x, np.where(inside, .0165 - .0055 * (1 - over), np.where(x < -L / 2 - .005, .008, .0165)) + .0007 * (i % 7), z]), rng.uniform(.010, .021) * np.interp(np.arange(7), [0, 2, 4, 6], [.5, 1, 1, .15]), weedy(rng)))
    blades(m, B)
    for i in range(twigs): twig(m, (rng.uniform(-L * .45, -L * .1), .0215, rng.uniform(-.12, .12)), rng.uniform(-.4, 1.3), rng.uniform(.14, .27), rng)

def pad(m, pts, y0, y1, c, b=.0028):
    """Raised metal on a casting: a small flat-topped lump with sloping sides."""
    p = np.asarray(pts, float); mid = p.mean(0); q = mid + (p - mid) * (1 - b / np.linalg.norm(p - mid, axis=1, keepdims=True).mean()); n = len(p); r = lambda v, y: np.column_stack([v[:, 0], v[:, 0] * 0 + y, v[:, 1]]); A, B = r(p, y0), r(q, y1); T, N = [], []
    for i in range(n):
        k = (i + 1) % n; d = (p[i] + p[k]) / 2 - mid; d = norm(np.array([d[0], np.linalg.norm(d) * .9, d[1]])); T += [[A[i], A[k], B[k]], [A[i], B[k], B[i]]]; N += [[d] * 3] * 2
    for i in range(1, n - 1): T.append([B[0], B[i], B[i + 1]]); N.append([(0, 1, 0)] * 3)
    m.tris(T, N, c, METAL)

def cover(m, rng, R=.165, look='rose', stone=.56, c=STN, weed=0):
    """An iron plate over a hole in a flagstone: a coal cellar's, or the waterworks'. Cast with something to grip a wet boot."""
    joint(m, stone, stone, wide=.011); n = 24; a = np.linspace(0, TAU, n + 1); ci = np.stack([np.cos(a), np.sin(a)], 1); sq = ci / np.maximum(np.abs(ci).max(1, keepdims=True), 1e-6); sq = sq * stone / 2
    ring = lambda p, y: np.column_stack([p[:, 0], a * 0 + y, p[:, 1]]); tone = mix(c, STN2, .4) * rng.uniform(.72, .88); w0 = rng.uniform(0, 40)
    sheet(m, [ring(sq, -.004), ring(sq * .994, .0062), ring(sq * .955, .0114), ring(ci * (R + .040), .0120), ring(ci * (R + .013), .0110), ring(ci * (R + .008), .0050)], lambda P: tone * (.80 + .4 * noise(P * 9 + w0))[..., None], STONE, 34)
    flat(m, ci[:-1] * (R + .010), .0052, JOINT); j = len(m.P); m.lathe([(R, .002), (R, .0105), (R - .003, .0130), (R - .015, .0130), (R - .018, .0092), (0, .0092)], '#232628', METAL, 24); y0, y1, q = .0088, .0142, R - .022
    at = lambda r, t: (r * math.cos(t), r * math.sin(t))
    if look == 'rose':                                         # eight petals round a boss, with a seed between each two
        for i in range(8):
            t = i * TAU / 8; e = [(.30, 0), (.42, .16), (.62, .27), (.82, .25), (.95, 0), (.82, -.25), (.62, -.27), (.42, -.16)]; pad(m, [at(q * r, t + s * 1.05) for r, s in e], y0, y1, '#8b9193'); pad(m, [at(q * .90 + .010 * math.cos(b), t + TAU / 16 + .010 / q * math.sin(b)) for b in np.arange(5) * TAU / 5], y0, y1, '#8b9193', .002)
        pad(m, [at(q * .20, t) for t in np.arange(10) * TAU / 10], y0, y1 + .001, '#8b9193')
    elif look == 'studs':
        for i, k in ((i, k) for i in range(-3, 4) for k in range(-3, 4) if (i + k) % 2 == 0 and math.hypot(i, k) < 3.3): pad(m, [np.array((i, k)) * q * .285 + at(q * .17, b * TAU / 4) for b in range(4)], y0, y1, '#6d7476', .005)
    else:                                                      # 'valve': two bars to lift it by, and rings
        for r in (.92, .66): m.lathe([(q * r + .002, y0), (q * r - .003, y1 - .0014), (q * r - .0075, y1), (q * r - .012, y1 - .0014), (q * r - .017, y0)], '#8b9193', METAL, 28, crease=180)
        for s in (-1, 1): pad(m, [(s * .030 + x, z) for x, z in ((-.008, -q * .42), (.008, -q * .42), (.008, q * .42), (-.008, q * .42))], y0, y1, '#8b9193')
        for t in np.arange(12) * TAU / 12: pad(m, [np.array(at(q * .765, t)) + at(.009, t + b * TAU / 4) for b in range(4)], y0, y1, '#8b9193', .002)
    foul(m, j, -.25, -.05, .0105)
    B = []
    for i in range(weed): t = rng.uniform(1.8, 3.4); u = np.linspace(0, rng.uniform(.5, 1.3), 6); r = R + rng.uniform(-.004, .055); B.append(ribbon(m, np.column_stack([r * np.cos(t + u), u * 0 + .0165 + .0006 * i, r * np.sin(t + u) + .01 * np.sin(u * 9)]), rng.uniform(.009, .018) * np.array([.4, 1, 1, .9, .6, .1]), weedy(rng)))
    blades(m, B)

def sett(m, rng, w, d, c=STN, y=.0125):
    """One pale dressed stone let in among the others."""
    joint(m, w, d, .014, .013); slab(m, w, d, .016, [(0, -.004), (.002, y - .0055), (.012, y)], tint(mix(c, STN2, .4), rng, .98, 1.18), STONE)

def inlay(m, pts, w, y, c, kind=METAL):
    """A strip let into a stone, seen from above: pts are (right, away from you)."""
    p = np.asarray(pts, float); q = np.vstack([p[0] - norm(p[1] - p[0]) * w * .45, p[1:-1], p[-1] + norm(p[-1] - p[-2]) * w * .45]) if len(p) > 2 else np.vstack([p[0] - norm(p[1] - p[0]) * w * .45, p[1] + norm(p[1] - p[0]) * w * .45]); T, C_ = ribbon(m, np.column_stack([q[:, 0], q[:, 0] * 0 + y, -q[:, 1]]), w, rgb(c) if isinstance(c, str) else c); m.tris(T, np.tile((0., 1., 0.), (len(T), 3, 1)), C_, kind)

def ringbolt(m, rng, r=.042, lie=40):
    """An iron ring in a stone, to tie an awning or a boat to."""
    sett(m, rng, .17, .17, STN); j = len(m.P)
    with m.at((0, .0125, 0)): m.lathe([(.024, 0), (.022, .004), (.012, .006), (.009, .017), (0, .019)], IRONB, METAL, 10); q = pr.loop(r, 15, 'xz'); q[:, 1] = .0055 + .010 * np.clip(-q[:, 0] / r, 0, 1); a = math.radians(lie); m.tube(np.column_stack([(q[:, 0] + r * .82) * math.cos(a) - q[:, 2] * math.sin(a), q[:, 1], (q[:, 0] + r * .82) * math.sin(a) + q[:, 2] * math.cos(a)]), .0062, IRONL, METAL, 5)
    foul(m, j, .1, .45)

def pitch(m, rng, no=7, w=2.9, d=1.9, last=False, ring=True):
    """One trader's ground on market days: corners in pale stone, and a brass number to find it by. You read it from +z."""
    with m.at((0, 0, .02)): sett(m, rng, .40, .30)
    for s in digits(no, .17): inlay(m, s - (0, .02), .031, .0160, '#2b2419', PLAIN)
    for i, s in enumerate(digits(no, .17)): inlay(m, s - (0, .02), .021, .0194 + .0004 * i, '#c4913c')
    for s in (-1, 1)[:1 + last]:
        for z, k in ((.02, -1), (-d, 1)):                      # a long stone and a short one, square to each other
            with m.at((s * w / 2, 0, z)): sett(m, rng, .115, .115)
            with m.at((s * w / 2, 0, z + k * .235)): sett(m, rng, .115, .33)
            for t in (-1, 1) if not (last and s > 0) else (-1,):
                with m.at((s * w / 2 + t * .235, 0, z)): sett(m, rng, .33, .115)
    if ring:
        with m.at((.55, 0, -d + .02)): ringbolt(m, rng, lie=rng.uniform(0, 360))

def worn(m, pts, w, rng, y=.0058, c='#fbf8ee', gone=.545, cell=.03):
    """A brushed line of old white paint on stone, thinned to nothing wherever feet and water have been at it. pts: (x, z)."""
    p = np.asarray(pts, float); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; n = max(3, round(s[-1] / cell)); u = np.linspace(0, s[-1], n + 1); q = np.column_stack([np.interp(u, s, p[:, 0]), np.interp(u, s, p[:, 1])]); d = norm(np.gradient(q, axis=0)); e = np.column_stack([-d[:, 1], d[:, 0]]); R, t = m.stack[-1]; E = []
    for k in (-1, 1):
        W = np.column_stack([q[:, 0], q[:, 0] * 0, q[:, 1]]) @ R.T + t + (0, k * .7, 0); f = .60 * fbm(W * 2.3 + 3, 2) + .40 * noise(W * 34); hw = w / 2 * np.clip((gone + .05 - f) / .07, 0, 1) * (.82 + .36 * noise(W * 61)); hw[[0, -1]] *= .7; E.append(q + e * (k * hw)[:, None])
    v = [np.column_stack([a[:, 0], a[:, 0] * 0 + y, a[:, 1]]) for a in E]; T = np.concatenate([np.stack([v[0][:-1], v[1][:-1], v[1][1:]], 1), np.stack([v[0][:-1], v[1][1:], v[0][1:]], 1)]); T = T[np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) > 1e-6]
    if len(T): m.tris(T, np.tile((0., 1., 0.), (len(T), 3, 1)), rgb(c) * (.78 + .3 * noise(T * 27))[..., None], PLAIN)

def hopscotch(m, rng, F=.870, W=.52):
    """Painted on a row of flags by someone with a tin of white left over, one to half a flag. Whoever's go it was left the sherd on 7. It runs off along x."""
    H = F / 2; o = dict(rng=rng); h = W / 2; e = .012
    for i in range(7): x = i * H + (.035 if i % 2 == 0 else 0); worn(m, [(x, -h + e * rng.normal()), (x + rng.normal(0, .005), h)], .032, **o)
    for s in (-1, 1):
        for i in range(3): worn(m, [(i * F + .035, s * h), (i * F + F * .5, s * (h + rng.normal(0, .006))), (i * F + F - .03, s * h)], .030, **o)
    for i in (3, 5): worn(m, [(i * H + .02, 0), (i * H + H - .03, .004)], .028, **o)
    a = np.linspace(-math.pi / 2, math.pi / 2, 14); worn(m, np.column_stack([6 * H + .03 + .38 * np.cos(a), h * np.sin(a)]), .032, **o)
    for no, i, z in ((1, 0, 0), (2, 1, 0), (3, 2, 0), (4, 3, -.13), (5, 3, .13), (6, 4, 0), (7, 5, -.13), (8, 5, .13)):
        s_ = .23 if z == 0 else .19; t = rng.normal(0, .09)
        for s in digits(no, s_): p = s @ np.array([[math.cos(t), math.sin(t)], [-math.sin(t), math.cos(t)]]); worn(m, np.column_stack([i * H + H / 2 + .015 + p[:, 1], z + p[:, 0]]), .026, cell=.022, gone=.60, **o)
    with m.at((5 * H + .30, .0085, -.17), yaw=35):               # blue and white, off a plate
        q = np.array([(-.030, -.018), (.008, -.027), (.034, -.006), (.020, .024), (-.022, .020)]); pad(m, q, 0, .0055, '#ddd9cc', .002); flat(m, q * .5 + (.002, -.002), .0087, '#3f6488', METAL)

def skiprope(m, rng, L=2.3):
    """Dropped as it was let go of, one handle here and one there."""
    p = curve([(-.62, .009, .10), (-.42, .008, .02), (-.20, .0068, -.16), (.10, .0068, -.22), (.33, .0068, -.04), (.22, .0068, .20), (-.05, .0068, .22), (-.13, .0068, .02), (.02, .0185, -.10), (.20, .0085, -.10), (.42, .0068, .12), (.62, .0075, .30), (.80, .0090, .34)], 4)
    p[:, [0, 2]] += .012 * (np.stack([noise(p * 23), noise(p * 23 + 5)], 1) - .5); m.tube(p, .0066, '#b5a274', LAID, 5)
    for a, b in ((p[0], p[1]), (p[-1], p[-2])):
        d = a - b; yaw = math.degrees(math.atan2(d[0], d[2]))
        with m.at(a, yaw=yaw, pitch=90): m.lathe([(0, -.012), (.0105, -.010), (.0125, .004), (.0095, .018), (.0120, .055), (.0135, .085), (.0100, .112), (.0135, .124), (.0085, .134), (0, .135)], tint('#4f7488', rng), PAINT, 10)


# ---- what fell ----
def tile(m, rng, a=None, b=None, c=TERRA, clean=False):
    """A roof tile, or as much of one as is left between the edges a(v) and b(v), lying on its two long sides. Along x, .47 by .33."""
    L, w, th, h = .47, .165, .013, .075; v = np.linspace(-1, 1, 8); q = np.sin(v * 1.42) / math.sin(1.42); e0 = v * 0 if a is None else a(v); e1 = v * 0 + 1 if b is None else b(v); n = 3; t = np.linspace(0, 1, n + 1); U = e0 + (e1 - e0) * t[:, None]; base = tint(c, rng, .74, 1.12)
    hy = h * (np.sqrt(1 - .92 * q * q) - .283) + 0 * U; W_ = w * (1 - .14 * U); O = np.stack([(U - .5) * L, hy + th, q * W_], -1); I = np.stack([(U - .5) * L, np.maximum(hy, 0), q * (W_ - th)], -1); dye = lambda k: (lambda P: base * k * (.80 + .42 * noise(P * 11))[..., None])
    pr.skin(m, O, dye(1), TILE, 60); i = len(m.P) - 1; up(m); pr.skin(m, I, dye(.62), TILE, 60); up(m); m.N[-1] = -m.N[-1]
    for A, B, d, k in ((O[0], I[0], (-1, 0, 0), a is None), (O[-1], I[-1], (1, 0, 0), b is None), (O[:, 0], I[:, 0], (0, 0, -1), 1), (O[:, -1], I[:, -1], (0, 0, 1), 1)):          # a broken edge is paler than a weathered one
        T = np.concatenate([np.stack([A[:-1], B[:-1], B[1:]], 1), np.stack([A[:-1], B[1:], A[1:]], 1)]); m.tris(T, np.tile(np.array(d, float), (len(T), 3, 1)), base * .7 if k else mix(base, '#e09a6c', .55), TILE)

def tilefall(m, rng, whole=2, halves=3, chips=9, c=TERRA, wide=1.1, deep=.55, at=None):
    """What came down off a roof: some whole, some in two with the halves not far apart, and bits. It fell from -z, so the bits went towards +z."""
    got = []
    def free(r, far=1.):
        for _ in range(200):
            p = np.array([rng.normal(0, wide * .5), rng.normal(0, deep * .5) * far + (far - 1) * deep * .6])
            if all(np.hypot(*(p - o)) > r + s for o, s in got): break
        got.append((p, r)); return p
    def jag(s): k = rng.uniform(0, 60); m0 = rng.uniform(.38, .62); sl = rng.normal(0, .10); return lambda v: np.clip(m0 + sl * v + .16 * (noise(np.stack([v * 3.1 + k, v * 0, v * 0], -1)) - .5) + .07 * (noise(np.stack([v * 9 + k, v * 0 + 3, v * 0], -1)) - .5) + s, .06, .94)
    def lay(p, yaw, over, f):
        j = len(m.P); lean = rng.normal(0, 4)
        with m.at((p[0], 0, p[1]), yaw=yaw):
            with m.at(pitch=lean, roll=180 * over + rng.normal(0, 3)): f()
            rest(m, j, .004)
    for i in range(whole): lay(free(.26), rng.uniform(0, 360), i % 2, lambda: tile(m, rng, c=c))
    for i in range(halves):
        p = free(.34); yaw = rng.uniform(0, 360); g = jag(0); d = np.array([math.cos(math.radians(yaw)), -math.sin(math.radians(yaw))]); s = rng.integers(1 << 30)
        lay(p + d * .06, yaw + rng.normal(0, 7), 0, lambda: tile(m, np.random.default_rng(s), g, None, c)); lay(p - d * .12, yaw + rng.normal(0, 22), i % 2, lambda: tile(m, np.random.default_rng(s), None, g, c))
    for i in range(chips):
        p = free(.05, rng.uniform(.8, 2.2)); r = rng.uniform(.018, .055); k = rng.integers(4, 7); a = np.sort(rng.uniform(0, TAU, k) * .35 + np.arange(k) * TAU / k * .8 + .2)
        with m.at((p[0], 0, p[1]), yaw=rng.uniform(0, 360), pitch=rng.normal(0, 7), roll=rng.normal(0, 7)): j = len(m.P); pad(m, np.stack([np.cos(a), np.sin(a) * .7], 1) * r, -.003, .010, tint(mix(c, '#d58d62', rng.uniform(0, .6)), rng, .7, 1.1), .002); m.K[-1][:] = TILE

def fallenshutter(m, rng, c=GREEN, w=.45, h=1.05):
    """It hung by one hinge for some years, and then it didn't. Face up, three slats short, silt on its lower rail."""
    j, k, l = len(m.P), len(m.proxy), len(m.col)
    with m.at((-w / 2, 0, h / 2), pitch=-90): pr.shutter(m, 1, w, h, c, rng)
    for i in range(len(m.P) - 1, j, -1):                       # its pins are still in the wall
        if np.ptp(pr.local(m, i)[..., 1]) > .08:
            for q in 'PNCKSG': del getattr(m, q)[i]
    del m.proxy[k:], m.col[l:]; i = j + 5; n = len(m.P[i]) // 4; keep = np.ones(n, bool); keep[[4, 5, 11]] = False; keep = np.repeat(keep, 4)
    for q in 'PNCKSG': getattr(m, q)[i] = getattr(m, q)[i][keep]
    rest(m, j, .006)
    with m.at((.02, 0, h * .2 + .03), yaw=0): pr.silt(m, -w / 2 + .05, -.02, w / 2 - .08, .25, rng, .022, 'f', 9, .36, y=.020)
    with m.at((.33, 0, .22), yaw=38): m.box((.30, .007, .046), tint(c, rng, .85, 1), WOOD, .002, pos=(0, .008, 0), fine=True)          # one of the slats

def hoop(m, rng, r=.32):
    """An iron hoop and the hooked stick you bowl it with."""
    j = len(m.P)
    with m.at((0, .003, 0), pitch=.8, roll=1.3): m.lathe([(r - .0045, .001), (r, 0), (r + .001, .013), (r, .026), (r - .0045, .025), (r - .0045, .001)], '#4a4f52', METAL, 30, arc=359.99, crease=50)
    foul(m, j, -.05, .30); m.tube(curve([(-.10, .036, -.46), (-.02, .035, -.31), (.07, .028, -.05), (.15, .0110, .16), (.17, .0095, .22)], 3), np.interp(np.linspace(0, 1, 13), [0, .8, 1], [.0125, .0105, .0085]), '#8a6d47', DEAD, 6); m.tube(curve([(.168, .0095, .21), (.175, .0095, .25), (.195, .0095, .268), (.215, .0095, .255), (.216, .0095, .235)], 3), .0045, IRONB, METAL, 4)
    B = []
    for i, t0 in enumerate(rng.uniform(1.6, 3.0, 7)): u = np.linspace(0, rng.uniform(.5, 1.0), 6); k = r + rng.uniform(-.05, .05); B.append(ribbon(m, np.column_stack([k * np.cos(t0 + u), u * 0 + .0320 + .0008 * i, k * np.sin(t0 + u) + .02 * np.sin(u * 8 + i)]), rng.uniform(.012, .022) * np.array([.4, 1, 1, .9, .6, .1]), weedy(rng)))
    blades(m, B)

def flatbox(m, rng, c='#a8895a'):
    """A fruit box somebody put a wheel over."""
    j = len(m.P)
    for i, (x, z, w, y) in enumerate(((0, -.135, 1, .010), (.01, -.045, -2, .0105), (-.02, .050, 2.5, .010), (.03, .140, -5, .0105))): pr.plank(m, (.50, .007, .072), c, (x, y, z), rng, .0015, .3, yaw=w)
    for x, w in ((-.215, 4), (.19, -7)): pr.plank(m, (.030, .012, .36), c, (x, .0215, .004), rng, .002, .3, yaw=w)
    pr.plank(m, (.23, .007, .070), c, (-.16, .0315, .05), rng, .0015, .3, yaw=33, roll=-3); pr.plank(m, (.27, .007, .070), c, (.33, .011, -.22), rng, .0015, .3, yaw=58); pr.plank(m, (.026, .012, .15), c, (-.40, .010, .16), rng, .002, .3, yaw=70); pr.weather(m, j, .62); flat(m, [(-.21, -.15), (.2, -.15), (.2, .15), (-.21, .15)], .0045, '#2f281d')

def drawer(m, rng):
    """It went over the tail of the cart, and nobody went back: a kitchen drawer, and the good spoons down the hill."""
    j = len(m.P); W, D, H, c = .40, .34, .075, pr.PINE
    with m.at((0, .006, 0), yaw=17):
        for s in (-1, 1): pr.plank(m, (.012, H, D), c, (s * W / 2, H / 2, 0), rng, .002, .2)
        pr.plank(m, (W, H, .012), c, (0, H / 2, -D / 2), rng, .002, .2); pr.plank(m, (W + .03, H + .02, .018), '#6f8a86', (0, H / 2 + .004, D / 2 + .01), rng, .003, .2, yaw=2.5); pr.plank(m, (W - .01, .006, D - .01), c, (0, .008, 0), rng, .001, .1); m.ball(.013, BRASS, METAL, (.006, H / 2 + .004, D / 2 + .032), 1, 8, 5)
        pr.weather(m, j, .22); pr.silt(m, -W / 2 + .01, -D / 2 + .01, W / 2 - .01, D / 2 - .005, rng, .020, 'rf', 9, .30, y=.0115)
        with m.at((-.07, .030, -.03), yaw=62, pitch=4): spoon(m, rng)
    for x, z, w, b in ((.13, .40, 25, 0), (-.17, .62, 110, 1), (.12, .93, -50, 0)):
        with m.at((x, 0, z), yaw=w): spoon(m, rng, b)
    with m.at((.0, .0005, .58), yaw=-64, scale=1.08): pr.fork(m, c='#c4c6bf')
    with m.at((.36, 0, .66)): j = len(m.P); dish(m, rng); foul(m, j, -.10, -.8, scale=30)

def dish(m, rng, r=.115, c='#dcd6c6', rim='#3a5f73'):
    """An enamel plate, as in props, for a street: a coloured edge, a lip and a well."""
    for a, k in (([(r * .60, .0012), (r * .72, .0140), (r * .97, .0225)], c), ([(r * .965, .0222), (r * 1.004, .0245), (r * .935, .0248)], rim), ([(r * .935, .0245), (r * .84, .0205), (r * .72, .0172), (r * .62, .0118), (r * .30, .0108), (0, .0106)], c)): m.lathe(a, k, METAL, 32, arc=359.99, flip=False if a[0][0] > a[-1][0] else None, solid=False)

def spoon(m, rng, bent=0):
    """A tinned spoon lying in its hollow; or one that has been under a wheel."""
    j = len(m.P); c = tint('#c4c6bf', rng, .85, 1.05); f = lambda s: lambda u, v: (lambda a, r: np.stack([.0205 * r * np.sin(a), .0090 - .0075 * (1 - r ** 2) - .0014 * s, -.066 + .032 * r * np.cos(a)], -1))(u * TAU, v)
    for s in (0, 1): m.grid(f(s), 11, 2, c, METAL); up(m)
    m.N[-1] = -m.N[-1]; k = [(0, .0080, -.035), (0, .0125, -.018), (0, .0095, .03), (0, .0045, .110)] if not bent else [(0, .0080, -.035), (0, .0125, -.018), (.010, .0190, .022), (.056, .0070, .040)]
    pr.strap(m, k, [.0085, .0060, .0072, .0135], (1, 0, 0) if not bent else (.75, 0, .66), c, .0020, METAL, 3); rest(m, j, .001)


# ---- what the water left ----
def wrack(m, rng, pts=((-1, 0, 0), (0, 0, .2), (1, 0, 0)), n=60, w=.10, twigs=8, shells=3):
    """The line where the last of the water stood: weed left in hanks, all combed one way, with twigs and a little silt under it. pts: (x, 0, z) along it."""
    p = curve(pts, 10); s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; at = lambda q: np.stack([np.interp(q, s, p[:, k]) for k in range(3)], -1)
    d = norm(np.gradient(p, axis=0)); e = np.column_stack([-d[:, 2], d[:, 0] * 0, d[:, 0]]); across = lambda q: np.stack([np.interp(q, s, e[:, k]) for k in range(3)], -1); k = max(3, n // 15); Q = np.sort(rng.uniform(.06, .94, k)) * s[-1]; big = rng.uniform(.5, 1.35, k) * np.interp(Q, [0, s[-1] * .2, s[-1] * .8, s[-1]], [.6, 1, 1, .6]); B = []
    for i in range(n // 3):                                    # single blades strung out between the hanks
        q, l = rng.uniform(0, s[-1]), rng.uniform(.20, .62); u = np.linspace(-.5, .5, 7); o = rng.normal(0, w * .45) + u * l * rng.normal(0, .22) + rng.uniform(.008, .040) * np.sin(u * rng.uniform(5, 10) + i); c = np.clip(q + u * l, 0, s[-1]); v = at(c) + across(c) * o[:, None]; v[:, 1] = .0085 + .00045 * (i % 8) + .002 * np.sin(u * 9 + i); B.append(ribbon(m, v, rng.uniform(.010, .026) * np.array([.3, .9, 1, 1, .8, .5, .08]), weedy(rng)))
    for q, b in zip(Q, big):
        o, a = at(np.array(q)), across(np.array(q)); yaw = math.degrees(math.atan2(-np.cross(a, (0, 1, 0))[2], np.cross(a, (0, 1, 0))[0]))
        rng.normal(0, w * .3); rng.normal(0, 14); rng.uniform(0, 40)
        lean, side = rng.normal(0, .28), rng.normal(0, w * .35)
        for i in range(int(round(11 * b))):                      # a hank: rooted together once, so it still lies together
            l = rng.uniform(.12, .42) * (.6 + .5 * b); u = np.linspace(0, 1, 6); g = lean + rng.normal(0, .22); c = (u - .35) * l; off = side + rng.normal(0, .022) + c * math.tan(g) * .8 + rng.uniform(.006, .034) * np.sin(u * rng.uniform(3, 8) + i); v = at(np.clip(q + c, 0, s[-1])) + across(np.clip(q + c, 0, s[-1])) * off[:, None]; v += d[0] * np.minimum(q + c, 0)[:, None] + d[-1] * np.maximum(q + c - s[-1], 0)[:, None]
            v[:, 1] = .0095 + .012 * b * np.exp(-(off - side) ** 2 / .0016) * np.interp(u, [0, .35, 1], [.6, 1, .15]) * rng.uniform(.5, 1.2) + .0004 * (i % 9); B.append(ribbon(m, v, rng.uniform(.010, .030) * np.array([.5, .95, 1, .85, .6, .08]), weedy(rng)))
    blades(m, B)
    for i in range(twigs):
        q = rng.uniform(.04, .96) * s[-1]; t = at(np.array(q)); k = int(np.clip(np.searchsorted(s, q), 1, len(s) - 1)); a = math.atan2(d[k][2], d[k][0]) + rng.normal(0, .6); o = across(np.array(q)) * rng.normal(0, w * .7); twig(m, t + o + (0, .015 + .003 * (i % 3), 0), a, rng.uniform(.12, .40), rng, rng.uniform(.0035, .0075))
    for i in range(shells):
        q = rng.uniform(.1, .9) * s[-1]; t = at(np.array(q)) + across(np.array(q)) * rng.normal(0, w * .9)
        with m.at(t + (0, .003, 0), yaw=rng.uniform(0, 360)): j = len(m.P); shell(m, rng, rng.uniform(.042, .062))

def toyboat(m, rng):
    """Somebody's best boat, run aground where the last of the pool gave out: mast gone by the board, sail still tied to it."""
    j = len(m.P); X = lambda u: (u - .47) * .36; b = lambda u: .064 * np.minimum(1, np.maximum(1 - np.maximum(u - .30, 0) ** 2.3 / .44, 0) ** .75) * np.interp(u, [0, .15, .3], [.78, .94, 1]); top = lambda u: .064 + .018 * (u - .35) ** 2 * 2.4; keel = lambda u: .006 * 0 + .030 * np.clip((u - .72) / .28, 0, 1) ** 2
    with m.at((0, 0, 0), yaw=0, roll=0, pitch=0):
        with m.at(pitch=36):
            def hull(u, v): a = (v - .5) * math.pi; w = b(u) * np.sign(np.sin(a)) * np.abs(np.sin(a)) ** .85; h = keel(u) + (top(u) - keel(u)) * (1 - np.cos(a) ** 1.15); return np.stack([X(u), h, w], -1)
            def paint(V): h = (V - m.stack[-1][1]) @ m.stack[-1][0][:, 1]; return np.where((h > .040)[..., None], rgb('#e3dcc8'), rgb('#2f6a8f')) * (.72 + .5 * noise(V * 45))[..., None]
            m.grid(hull, 14, 12, paint, PLAIN); pr.point_out(m, (0, .05, 0)); q = np.linspace(0, 1, 13); sheet(m, [np.array([(X(u), float(top(u)) - .006, s * float(b(u)) * .93) for s in (-1, 1)]) for u in q], '#a98a5d', DEAD)
            T = hull(np.zeros(13), np.linspace(0, 1, 13)); m.tris([[T[0], T[k], T[k + 1]] for k in range(1, 12)], [[(-1, 0, 0)] * 3] * 11, '#d0cab8', PLAIN)          # the transom, planked across just where the sides end
            for s in (-1, 1): m.tube([(X(u), float(top(u)) + .001, s * float(b(u)) * .985) for u in q[:-1]] + [(X(1.), float(top(1.)), 0)], .0032, '#c9b88f', DEAD, 4)          # a rubbing strake
            m.box((.085, .026, .052), '#d3b25f', PLAIN, .004, pos=(-.055, .072, 0), fine=True); m.box((.094, .005, .060), '#2f6a8f', PLAIN, .002, pos=(-.055, .087, 0)); m.tube([(.045, .055, 0), (.045, .090, .001)], [.0052, .0046], '#b79a68', DEAD, 6)
        rest(m, j, .004)
    y = .0065; m.tube([(.085, y, .055), (.18, y + .002, .13), (.265, y, .205)], [.0050, .0046, .0036], '#b79a68', DEAD, 6); w0 = rng.uniform(0, 30)
    def sail(u, v): o, e, f = np.array([.105, 0, .065]), np.array([.26, 0, .20]), np.array([.10, 0, .235]); P = (o + (e - o) * u[..., None]) * (1 - v[..., None]) + f * v[..., None]; P[..., 1] = .0045 + .013 * np.abs(np.sin(u * 5 + v * 4)) * np.sin(np.pi * np.clip(v, 0, 1)) + .006 * (v < .05); return P
    m.grid(sail, 7, 6, lambda V: rgb('#cfc3a4') * (.62 + .55 * noise(V * 30 + w0))[..., None], CLOTH); up(m); m.tube(curve([(.05, .070, .075), (.07, .020, .10), (.10, .005, .10), (.16, .004, .05), (.23, .004, .07), (.30, .004, .03)], 4), .0013, '#8a7a5c', CLOTH, 3)

def lostboot(m, rng, c='#55573a'):
    """The mud wanted it more than he did: gone over on its side, with weed caught round it."""
    with m.at((-.02, -.010, 0), pitch=-2): pr.boot(m, c, tip=90)
    B = [ribbon(m, np.column_stack([.10 * np.cos(t + u) * k, u * 0 + .026 + .001 * i, .06 + .16 * np.sin(t + u) * k]), .016 * np.array([.4, 1, 1, .9, .6, .1]), weedy(rng)) for i, (t, k) in enumerate(zip(rng.uniform(2.6, 4.4, 7), rng.uniform(.95, 1.35, 7))) for u in [np.linspace(0, .9, 6)]]; blades(m, B)

def mussels(m, rng, n=11, r=.17):
    """A clump the current rolled up, some still in pairs."""
    got = []
    for i in range(n):
        for _ in range(60):
            p = rng.normal(0, r * .5, 2) * (1.4, .7)
            if all(np.hypot(*(p - q)) > .058 for q in got): break
        got.append(p); L = rng.uniform(.045, .068); a = rng.uniform(0, 360)
        with m.at((p[0], .003, p[1]), yaw=a):
            if i % 3 == 0:
                for s in (-1, 1):
                    with m.at((s * .006, 0, 0), yaw=s * 13, roll=s * 7): shell(m, rng, L)
            else:
                o = rng.random() < .2; j = len(m.P)
                with m.at(roll=180 * o + rng.normal(0, 9), pitch=rng.normal(0, 5)): shell(m, rng, L)
                lift(m, j, .011 * o)

def snapped(m, rng, c='#4f7488'):
    """An oar in two pieces, not far apart. What broke it isn't there."""
    def shaft(pts, r, splinter, seg=8):                        # splinter: which end tore
        p = np.asarray(pts, float); d = norm(p[-1] - p[0]); s = np.array([-d[2], 0, d[0]]); a = np.linspace(0, TAU, seg + 1); V = [q + np.outer(np.cos(a), s) * k + np.outer(np.sin(a), (0, 1, 0)) * k for q, k in zip(p, r)]; g = rng.uniform(.0, .16, seg); g = np.r_[g, g[0]] * np.r_[1, .3, 1, .2, .8, .4, 1, .3, 1][:seg + 1]; i = -1 if splinter > 0 else 0; tip = V[i] + d * splinter * g[:, None]; core = V[i] * 0 + p[i] - d * splinter * .03 + (0, .001, 0)
        V = (V + [tip, core]) if splinter > 0 else ([core, tip] + V); j = len(m.P); pr.skin(m, V, tint(WOODL, rng, .8, 1), DEAD, 60); R, t = m.stack[-1]; e = R @ d; q = m.P[-1] - (R @ p.mean(0) + t); q = q - (q @ e)[..., None] * e; w = np.sign((m.N[-1] * q).sum((1, 2)).sum()); m.N[-1] = m.N[-1] * (w or 1)
    shaft([(-1.25, .021, 0), (-1.0, .020, .002), (-.5, .024, .003), (-.02, .026, 0)], [.018, .0165, .0235, .0255], 1); m.tube([(-1.27, .020, 0), (-1.13, .0195, .001)], [.0205, .0205], '#5d4030', CLOTH, 8)
    with m.at((.14, 0, .10), yaw=-19):
        shaft([(.12, .024, 0), (.45, .022, 0), (.86, .018, 0)], [.0245, .0225, .018], -1)
        with m.at((0, .017, 0), roll=-90, pitch=0): m.grid(lambda u, v: (lambda a, w, t: np.stack([t * np.sin(a), .80 + v * .62, w * np.cos(a)], -1))(u * TAU, np.interp(v, [0, .3, .75, .97, 1], [.020, .058, .076, .072, .055]), np.interp(v, [0, .25, 1], [.018, .012, .006])), 12, 7, lambda V: rgb(c) * (.75 + .5 * noise(V * 9))[..., None], PAINT); pr.face_out(m)

def links(m, rng, p, L=.118, w=.074, r=.0105):
    """Chain laid along p, each link lying the way the one before it lets it."""
    s = np.r_[0, np.cumsum(np.linalg.norm(np.diff(p, axis=0), axis=1))]; step = L - 2.35 * r; a = np.r_[np.linspace(-math.pi / 2, math.pi / 2, 4), np.linspace(math.pi / 2, 3 * math.pi / 2, 4)]; a = np.r_[a, a[0]]; k = np.r_[np.ones(4), -np.ones(4), 1] * (L / 2 - w / 2); o = np.column_stack([a * 0, np.sin(a) * (w / 2 - r) * 1., np.cos(a) * (w / 2 - r) + k])
    for i in range(int(s[-1] / step)):
        q, e = (np.array([np.interp((i + t) * step, s, p[:, j]) for j in range(3)]) for t in (0., 1.)); d = e - q; t = math.radians((24 if i % 2 else 122) + rng.normal(0, 9)); j = len(m.P)
        with m.at((q[0], q[1], q[2]), yaw=math.degrees(math.atan2(d[0], d[2]))): m.tube(np.column_stack([o[:, 1] * math.cos(t), o[:, 1] * math.sin(t), o[:, 2] + step / 2]), r, tint(IRONL, rng, .75, 1.05), METAL, 4); m.P[-1] = m.P[-1] - m.stack[-1][0] @ np.array([0, pr.local(m, -1)[..., 1].min() + .003, 0])

def mooring(m, rng):
    """A ring in the quay, two fathoms of chain, and the anchor nobody had time to ship."""
    ringbolt(m, rng, .058, 200); j = len(m.P); p = curve([(-.115, 0, -.03), (-.32, 0, .10), (-.62, 0, .02), (-.80, 0, -.28), (-.62, 0, -.52), (-.30, 0, -.50), (-.02, 0, -.66), (.30, 0, -.60), (.62, 0, -.36), (.92, 0, -.30)], 8); links(m, rng, p)
    with m.at((.902, .024, -.30), yaw=-16):                      # it lies on one side, its stock folded along it
        m.tube(pr.loop(.034, 13, 'xz', (.030, 0, 0)), .0085, IRONL, METAL, 6); m.tube([(.055, 0, 0), (.25, .001, 0), (.62, 0, 0)], [.0165, .0185, .0225], IRONB, METAL, 8); m.tube(curve([(.42, 0, -.255), (.545, 0, -.185), (.622, 0, 0), (.545, 0, .185), (.42, 0, .255)], 4), np.interp(np.linspace(0, 1, 17), [0, .5, 1], [.010, .022, .010]), IRONB, METAL, 8)
        for s in (-1, 1):
            with m.at((.452, 0, s * .222), yaw=-s * 36): pad(m, [(-.060, 0), (-.012, -.046), (.055, -.030), (.062, 0), (.055, .030), (-.012, .046)], -.012, .013, IRONB, .006)
        m.tube([(.10, .0245, -.030), (.40, .0265, .050)], .0105, IRONL, METAL, 6); m.ball(.017, IRONL, METAL, (.10, .0245, -.030), 1, 8, 5); m.ball(.017, IRONL, METAL, (.40, .0265, .050), 1, 8, 5)
    foul(m, j, .0, .50)

def flaps(m, rng, W=1.24, D=.92):
    """The way down to a cellar, shut: two leaves in a stone rim, with a ring to each."""
    joint(m, W, D, .02); slab(m, W, D, .02, [(0, -.004), (.003, .010), (.014, .0165), (.082, .0165), (.090, .0050)], tint(STN2, rng), STONE, fill=False); w, d = W - .18, D - .18; m.box((w, .002, d), '#120e0a', DEAD, 0, pos=(0, .0036, 0), solid=False); j = len(m.P)          # the dark of the cellar, between the boards
    for s in (-1, 1):
        n = 3; b = (w / 2 - .005) / n
        for i in range(n): pr.plank(m, (b - .005, .014, d - .008), '#8b7357', (s * (.006 + b * (i + .5)), .0085, 0), rng, .003, .12)
    pr.weather(m, j, .55); j = len(m.P)
    for s in (-1, 1):
        for z in (-.25, .25):
            with m.at((s * (w / 2 - .005), .0158, z)): m.box((.36, .0058, .040), '#2a2e31', METAL, .0015, pos=(-s * .165, .0029, 0), fine=True); [pad(m, [(-s * x + .008 * math.cos(t), .008 * math.sin(t)) for t in np.arange(5) * TAU / 5], .0055, .0092, IRONL, .002) for x in (.05, .17, .30)]
        with m.at((s * .11, .0158, 0)): m.lathe([(.020, 0), (.018, .003), (.008, .004), (.006, .011), (0, .012)], IRONB, METAL, 9); m.tube(pr.loop(.036, 13, 'xz', (0, .0065, .031)), .0050, IRONL, METAL, 5)
    foul(m, j, -.15, .30); pr.silt(m, -w / 2, -d / 2, w / 2 * .7, d / 2 * .2, rng, .010, 'lb', 9, .52, y=.0158)


D = lambda x, z, yaw=0, seed=0, **k: (grating, x, z, yaw, seed, k)
PLACES = [
    # the square: a hopscotch and its rope where the flags run out to the west, a row of market pitches before the bandstand
    (hopscotch, -8.45, 1.0, 180, 4, {}), (skiprope, -10.1, -1.55, 28, 5, {}),
    *[(pitch, 17.2 + i * 2.9, -1.2, 0, 20 + i, dict(no=11 + i, last=i == 1, ring=i == 0)) for i in range(2)], (flatbox, 17.35, -2.15, 24, 6, {}),
    (cover, -9.4, -4.4, 10, 7, dict(R=.27, look='studs', stone=.84, weed=9)),
    (toyboat, -27.6, -1.25, 25, 8, {}), (wrack, -27.4, -1.75, 0, 9, dict(pts=((-2.0, 0, .9), (-1.1, 0, .15), (.0, 0, -.1), (1.0, 0, .25), (1.8, 0, 1.0)), n=80, w=.13, twigs=11, shells=4)),
    (flaps, -23.7, -9.95, 0, 10, {}),
    (wrack, -19.9, 6.75, 0, 11, dict(pts=((-1.9, 0, -.9), (-1.0, 0, -.2), (.0, 0, .1), (1.1, 0, .05), (2.1, 0, -.5)), n=55, w=.11, twigs=8, shells=2)),
    D(-21.5, 12.2, 0, 30), D(3.8, 12.2, 180, 31, silt=.8, caught=18),
    (tilefall, 30.7, -5.3, -90, 12, dict(whole=2, halves=3, chips=9, wide=1.3, deep=.7)),
    # the upper street
    (tilefall, -17.2, -45.9, 0, 13, dict(whole=2, halves=3, chips=8, c=TERRA2, wide=1.5)), (hoop, -28.2, -44.4, 30, 14, {}),
    (fallenshutter, 27.1, -36.55, 200, 15, {}), (cover, 21.3, -46.2, 0, 17, dict(look='rose')),
    D(-20.4, -41.5, 0, 34, caught=18, silt=.75), D(7, -41.5, 0, 35, caught=9, silt=.3), D(27.6, -41.5, 0, 37, silt=.9),
    (cover, 14.2, -43.4, 0, 19, dict(R=.20, look='valve', stone=.62)),
    (wrack, 9.4, -44.3, 0, 40, dict(pts=((-1.7, 0, .2), (-.6, 0, -.1), (.5, 0, .1), (1.6, 0, -.35)), n=45, w=.10, twigs=7, shells=2)),
    # the lower street
    (tilefall, -19.9, 26.05, 180, 42, dict(whole=1, halves=3, chips=8, wide=1.3, deep=.6)),
    D(-24.4, 21.4, 0, 43), D(-5.6, 21.4, 180, 44, silt=.95, caught=18),
    (wrack, 10.35, 20.9, 0, 50, dict(pts=((-1.3, 0, .9), (-.5, 0, .45), (.15, 0, -.1), (.35, 0, -.9)), n=45, w=.10, twigs=6, shells=3)),
    # the quay
    (mooring, 6.4, 48.0, 0, 51, {}), (snapped, -1.2, 45.6, 24, 52, {}), D(-2.2, 43, 0, 54, silt=.7), D(20.4, 43, 180, 55), (mussels, -9.8, 49.3, 0, 56, dict(n=12)),
    (tilefall, -9.6, 37.95, 180, 58, dict(whole=0, halves=3, chips=9, wide=1.1, deep=.8)),
    # the hill
    (drawer, -38.6, -8.3, 0, 59, {}), D(-41, -22.6, -90, 60, silt=.2, gone=(6,)), D(-41, 9.4, -90, 62, silt=.4), D(-41, 25.4, -90, 63, silt=.9, caught=18),
    (tilefall, -45.3, 34.3, 90, 64, dict(whole=2, halves=2, chips=8, wide=1.4, deep=.7)), (lostboot, -44.6, 25.6, 60, 65, {}),
    (wrack, -41.2, -1.3, 0, 66, dict(pts=((-1.9, 0, -.7), (-.9, 0, -.1), (.1, 0, .35), (1.0, 0, .0), (1.8, 0, -.6)), n=60, w=.11, twigs=9, shells=2)),          # where the hill eases, and the water let go of what it had
]


def strew(m, lies):
    land = Land(lies)
    for f, x, z, yaw, seed, k in PLACES: put(m, land, f, x, z, yaw, seed, **k)
    return m
