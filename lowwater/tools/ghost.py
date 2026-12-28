"""Is what you see what you bump into? From places all over the town, looks from shin to chest both at what is drawn and at what is solid.
cd tools && python3 ghost.py [looks] [gap in m] [views_out.json]        reads what town.py last built (../build/cache)
Lists things drawn but not solid (you can stand in it), solid but not drawn (you walk into nothing), and floors that aren't where they look"""
import json, pickle, sys
import numpy as np
from town import CHUNKS, HALLS
from stands import WEED, scene

looks = int(sys.argv[1]) if len(sys.argv) > 1 else 20000; gap = float(sys.argv[2]) if len(sys.argv) > 2 else .20; rng = np.random.default_rng(4)
T, N, who, S, names = [], [], [], [], ['?']
for c in CHUNKS:
    if c == 'meadow': continue
    m = pickle.load(open(f'../build/cache/{c}.mesh', 'rb'))[1]; tag = np.zeros(len(m.P), int); size = np.full(len(m.P), 10 ** 9); S += [np.asarray(q, 'f4').reshape(-1, 3, 3) for q in m.col]
    for t, a, b in m.tags:
        names.append(f'{t} ({c})'); s = np.arange(a, b); s = s[size[s] > b - a]; tag[s] = len(names) - 1; size[s] = b - a
    names.append(c); tag[tag == 0] = len(names) - 1
    for i, P in enumerate(m.P):
        if len(P) and m.K[i][0] != WEED: T.append(np.asarray(P, 'f4')); N.append(np.asarray(m.N[i], 'f4').mean(1)); who.append(np.full(len(P), tag[i]))
T, N, who, S = map(np.concatenate, (T, N, who, S)); seen, solid = scene(T), scene(S)
def cast(sc, o, d): r = sc.run(o.astype('f4'), np.broadcast_to(d, o.shape).astype('f4'), output=1); return r['primID'], np.where(r['primID'] < 0, 1e3, r['tfar'])
o = np.stack([rng.uniform(-56, 44, looks), rng.uniform(-24, 5, looks), rng.uniform(-60, 56, looks)], 1); k = rng.random(looks) < .12; o[k] = np.stack([rng.uniform(-6, 6, k.sum()), np.full(k.sum(), 3.), rng.uniform(-97, -86, k.sum())], 1)
k = rng.random(looks) < .45; h_ = np.array(HALLS)[rng.integers(len(HALLS), size=looks)]; f = rng.uniform(-.95, .95, (looks, 2)); o[k, 0] = (h_[:, 0] + f[:, 0] * h_[:, 2])[k]; o[k, 2] = (h_[:, 1] + f[:, 1] * h_[:, 3])[k]
down = np.array([0, -1, 0.]); h, t = cast(solid, o, down); G = np.cross(S[:, 1] - S[:, 0], S[:, 2] - S[:, 0]); G /= np.maximum(np.linalg.norm(G, axis=1), 1e-9)[:, None]; ok = (h >= 0) & (t < 30) & (np.abs(G[h][:, 1]) > .85)
for x, z, base, w, d, yaw, seed in json.load(open('../build/town.json'))['lots']:          # nobody gets into a shut house, or onto a roof
    if yaw % 180: w, d = d, w
    near = (np.abs(o[:, 0] - x) < w / 2 + .1) & (np.abs(o[:, 2] - z) < d / 2 + .1); ok &= ~near if not any(np.hypot(x - q[0], z - q[1]) < 1.5 for q in HALLS) else ~(near & (o[:, 1] - t > base + 3.5))
o = o[ok]; o[:, 1] -= t[ok]
ring = np.stack([np.cos(np.arange(8) * np.pi / 4), np.zeros(8), np.sin(np.arange(8) * np.pi / 4)], 1); room = np.ones(len(o), bool)          # and there has to be room for a body
for y in (.27, .40, .55, .70, .85, 1.0, 1.3, 1.6):
    for d in ring: room &= cast(solid, o + (0, y, 0), d)[1] > .24
o = o[room]; print(len(o), 'places')
found = {}
def note(kind, name, p, eye, by): q = found.setdefault((kind, name) + tuple(np.round(p / 1.0).astype(int)), [0, 0., None, None]); q[0] += 1; (q.__setitem__(slice(1, 4), [by, p, eye]) if by > q[1] else None)
h, t = cast(seen, o + (0, .5, 0), down); d = .5 - t                    # what you see underfoot, over what you stand on
for i in np.flatnonzero((np.abs(d) > .05) & (h >= 0)): note('floor looks %s than it is' % ('higher' if d[i] > 0 else 'lower'), names[who[h[i]]], o[i], o[i] + (0, 1.6, 0), abs(min(d[i], 3)))
ring = np.stack([np.cos(np.arange(16) * np.pi / 8), np.zeros(16), np.sin(np.arange(16) * np.pi / 8)], 1)
near, what, at = np.full(len(o), 9.), np.zeros(len(o), int), np.zeros((len(o), 3))          # where a body can stand, does anything drawn go through the middle of it?
for y in (.30, .55, .80, 1.05, 1.30, 1.55):
    for d in ring:
        h, t = cast(seen, o + (0, y, 0), d); k = t < near; near[k], what[k], at[k] = t[k], h[k], o[k] + (0, y, 0) + d * t[k, None]
for i in np.flatnonzero(near < .10): note('stand in the middle of', names[who[what[i]]], at[i], o[i] + (0, 1.6, 0) - (at[i] - o[i]) * (1, 0, 1) * 6, .1 - near[i])
for j in range(12):                                           # and does anything stop it that isn't there, from the shin to the chest?
    a = rng.uniform(0, 2 * np.pi, len(o)); d = np.stack([np.cos(a), 0 * a, np.sin(a)], 1); s, t = np.full(len(o), 9.), np.full(len(o), 9.)
    for y in (.457, .871, 1.343): s = np.minimum(s, cast(solid, o + (0, y, 0), d)[1])
    for y in (.15, .30, .45, .60, .75, .90, 1.05, 1.20, 1.35, 1.5): t = np.minimum(t, cast(seen, o + (0, y, 0), d)[1])
    for i in np.flatnonzero((s < 2.5) & (t > s + gap)): note('walk into nothing', '', o[i] + (0, .9, 0) + d[i] * s[i], o[i] + (0, 1.6, 0), min(t[i] - s[i], 3))
V, total = {}, {}
for (kind, name, *_), (n, by, p, e) in sorted(found.items(), key=lambda q: -q[1][0]):
    k = kind, name; total.setdefault(k, []).append((n, by, p, e))
for (kind, name), l in sorted(total.items(), key=lambda q: -sum(x[0] for x in q[1])):
    print(f'{sum(x[0] for x in l):6d}  {kind:26s} {name:26s} in {len(l):3d} spots:', '; '.join(f'{x[2].round(1)} {x[1]:.2f} m' for x in l[:6]))
    if len(V) < 40: V[f'g{len(V):02d}'] = dict(eye=l[0][3].tolist(), look=l[0][2].tolist(), evening=.1, water=-28., wet=-14., fov=70)
if len(sys.argv) > 3: json.dump(V, open(sys.argv[3], 'w'))
