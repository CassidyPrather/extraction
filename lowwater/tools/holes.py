"""Where can you see the back of something? Backs aren't drawn, so each is a hole you'd see through.
cd tools && python3 holes.py [looks]        reads what town.py last built (../build/cache)
Stands all over the town at heights an eye can be at, near walls and things too, and looks every way."""
import json, pickle, sys
import numpy as np
from scipy.spatial import cKDTree
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh
from town import CHUNKS, HALLS, WEED, TILE

rng = np.random.default_rng(int(sys.argv[4]) if len(sys.argv) > 4 else 3); looks = int(sys.argv[1]) if len(sys.argv) > 1 else 6000
T, N, who, kind, names = [], [], [], [], ['?']
for c in CHUNKS:
    m = pickle.load(open(f'../build/cache/{c}.mesh', 'rb'))[1]; tag = np.zeros(len(m.P), int)
    for t, a, b in m.tags: names.append(f'{t} ({c})'); tag[a:b] = np.where(tag[a:b] == 0, len(names) - 1, tag[a:b])
    names.append(c); tag[tag == 0] = len(names) - 1
    for i, P in enumerate(m.P):
        if m.K[i][0] == WEED: continue
        T.append(P); N.append(m.N[i]); who.append(np.full(len(P), tag[i])); kind.append(np.full(len(P), m.K[i][0]))
T, N, who = np.concatenate(T).astype('f4'), np.concatenate(N).mean(1), np.concatenate(who); kind = np.concatenate(kind)
g = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); area = np.linalg.norm(g, axis=1); g *= np.sign((g * N).sum(1))[:, None]          # as finish() winds them
s = rs.EmbreeScene(); TriangleMesh(s, T); down = np.array([0, -1, 0], 'f4')
def cast(o, d): r = s.run(o.astype('f4'), d.astype('f4'), output=1); return r['primID'], r['tfar']

home = rng.random(looks) < .15                                # ground under foot, then up to the eye
o = np.stack([rng.uniform(-56, 44, looks), rng.uniform(-24, 5, looks), rng.uniform(-60, 56, looks)], 1); o[home] = np.stack([rng.uniform(-6, 6, home.sum()), np.full(home.sum(), 3.), rng.uniform(-97, -86, home.sum())], 1)
inn = (rng.random(looks) < .35) & ~home; h_ = np.array(HALLS)[rng.integers(len(HALLS), size=looks)]; f_ = rng.uniform(-.9, .9, (looks, 2)); o[inn, 0] = (h_[:, 0] + f_[:, 0] * h_[:, 2])[inn]; o[inn, 2] = (h_[:, 1] + f_[:, 1] * h_[:, 3])[inn]          # a third of the time, indoors
hit, far = cast(o, np.broadcast_to(down, o.shape)); ok = (hit >= 0) & (far < 30); ok[ok] = (g[hit[ok]][:, 1] > .85 * area[hit[ok]]) & (kind[hit[ok]] != TILE)
for x, z, base, w, d, yaw, seed in json.load(open('../build/town.json'))['lots']:          # nobody gets into a shut house
    if yaw % 180: w, d = d, w
    if not any(np.hypot(x - h[0], z - h[1]) < 1.5 for h in HALLS): ok &= ~((np.abs(o[:, 0] - x) < w / 2 + .1) & (np.abs(o[:, 2] - z) < d / 2 + .1))
    else: ok &= ~((np.abs(o[:, 0] - x) < w / 2 + .1) & (np.abs(o[:, 2] - z) < d / 2 + .1) & (o[:, 1] - far > base + 3.5))
o = o[ok]; o[:, 1] -= far[ok]; o[:, 1] += rng.uniform(.5, 1.9, len(o))
up, _ = cast(o, -np.broadcast_to(down, o.shape)); q = up >= 0; bad = np.zeros(len(o), bool); bad[q] = (g[up[q]][:, 1] > 0); o = o[~bad]          # not inside anything
D = rng.normal(size=(600, 3)); D /= np.linalg.norm(D, axis=1)[:, None]; seen = {}
for e in o:
    hit, far = cast(np.broadcast_to(e, D.shape), D); k = (hit >= 0) & (far > .12) & (far < 25)
    k[k] = (g[hit[k]] * D[k]).sum(1) > .10 * area[hit[k]]
    if k.mean() > .25: continue                               # stood in a wall
    for h, f in zip(hit[k], far[k]): seen.setdefault(who[h], []).append((e, T[h].mean(0), f, h))
print(len(o), 'places')
# cloth is two layers back to back: fine, whichever the ray met
hs = np.array(sorted({x[3] for l in seen.values() for x in l})); V = T.reshape(-1, 3); vn = np.repeat(g / np.maximum(area, 1e-12)[:, None], 3, 0); ok2 = set()
near = cKDTree(V); p = T[hs].mean(1); r = np.linalg.norm(T[hs] - p[:, None], axis=2).max(1) + .012
for h, c, i, R in zip(hs, p, near.query_ball_point(p, np.minimum(r, .6)), r):
    i = np.array(i, int); n = g[h] / area[h]; off = np.abs((V[i] - c) @ n); lay = i[(off < .014 + .1 * R) & (vn[i] @ n < -.6)]
    if len(lay) >= 3: ok2.add(h)
seen = {w: [x[:3] for x in l if x[3] not in ok2] for w, l in seen.items()}
spots = {}
for w, l in seen.items():
    for e, p, f in l: spots.setdefault((w, *np.round(p / 1.2).astype(int)), []).append((f, e, p))
rank = sorted(spots.items(), key=lambda x: -len(x[1])); views = {}
print(sum(map(len, spots.values())), 'looks in', len(o) * len(D), 'met the back of something, in', len(spots), 'spots')
for i, (k, l) in enumerate(rank[:int(sys.argv[2]) if len(sys.argv) > 2 else 24]):
    f, e, p = min(l, key=lambda x: abs(x[0] - 1.5)); views['b%02d' % i] = dict(eye=e.round(3).tolist(), look=p.round(3).tolist(), evening=.2, water=-27. if e[2] > -80 else 0., wet=-14., fov=60, lantern=True)
    print('b%02d %5d  %-28s %.2f m, from %s at %s' % (i, len(l), names[k[0]], f, e.round(2), p.round(2)))
if len(sys.argv) > 3: json.dump(views, open(sys.argv[3], 'w'))
