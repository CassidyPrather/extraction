"""What is buried in something else but for a sliver? Pieces almost wholly hidden, where the little that shows stands a few millimetres proud of what hides the rest.
cd tools && python3 slivers.py [views_out.json]        reads what town.py last built (../build/cache)"""
import json, pickle, sys
import numpy as np
from town import CHUNKS
from stands import WEED, scene

T, N, piece, info = [], [], [], []
for c in CHUNKS:
    if c in ('shore', 'meadow'): continue
    m = pickle.load(open(f'../build/cache/{c}.mesh', 'rb'))[1]; tag = [''] * len(m.P); size = [10 ** 9] * len(m.P)
    for t, a, b in m.tags:
        for i in range(a, b):
            if b - a < size[i]: tag[i], size[i] = t, b - a
    for i, P in enumerate(m.P):
        if not len(P) or m.K[i][0] == WEED: continue
        T.append(np.asarray(P, 'f4')); N.append(np.asarray(m.N[i], 'f4').mean(1)); piece.append(np.full(len(P), len(info))); info.append((c, tag[i], int(m.K[i][0]), i, m.C[i].reshape(-1, 3).mean(0).round(2)))
T, N, piece = np.concatenate(T), np.concatenate(N), np.concatenate(piece); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-9)[:, None]; sc = scene(T); rng = np.random.default_rng(5)
area = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2; whole = np.bincount(piece, area, len(info)); ground = np.array([q[0] == 'ground' for q in info])
def cast(o, d): r = sc.run(o.astype('f4'), d.astype('f4'), output=1); return r['primID'], r['tfar']
shown, proud, where = np.zeros(len(info)), np.zeros(len(info)), {}
for lo in range(0, len(T), 1000000):                          # a few points on every face: does any way out from there go anywhere?
    f = np.arange(lo, min(lo + 1000000, len(T))); f = f[(area[f] > 1e-7) & ~ground[piece[f]]]; k = np.clip((area[f] / 2e-4).astype(int), 1, 12); f = np.repeat(f, k); a = area[f] / np.repeat(k, k)
    u, v = np.sqrt(rng.random(len(f)))[:, None], rng.random(len(f))[:, None]; p = T[f, 0] * (1 - u) + T[f, 1] * u * (1 - v) + T[f, 2] * u * v; n = N[f]; out = np.zeros(len(f), bool)
    for _ in range(5):
        i = np.flatnonzero(~out); d = rng.normal(size=(len(i), 3)); d /= np.linalg.norm(d, axis=1)[:, None]; d = d * .9 + n[i]; d /= np.linalg.norm(d, axis=1)[:, None]; h, t = cast(p[i] + n[i] * 4e-4, d); front = (h < 0) | ((N[h] * d).sum(1) < 0); out[i] = front & ((h < 0) | (t > .30))
    i = np.flatnonzero(out); np.add.at(shown, piece[f[i]], a[i]); h, t = cast(p[i] - n[i] * 1e-4, -n[i]); x = i[(h >= 0) & (piece[h] != piece[f[i]]) & (t < .012) & ((N[h] * n[i]).sum(1) > .6)]          # and is something else just under it, facing the same way?
    np.add.at(proud, piece[f[x]], a[x])
    for j in x[rng.permutation(len(x))]: where.setdefault(piece[f[j]], (p[j], n[j]))
part = shown / np.maximum(whole, 1e-9); q = np.flatnonzero((part < .06) & (proud > .55 * shown) & (proud > 3e-4)); q = q[np.argsort(-proud[q])]; print(len(info), 'pieces,', len(q), 'slivers'); V, seen = {}, {}
for i in q:
    c, t, k, no, col = info[i]; p, n = where[i]; seen[c, t, k] = seen.get((c, t, k), 0) + 1
    if seen[c, t, k] <= 5: print(f'{proud[i] * 1e4:7.1f} cm2 of {whole[i]:6.2f} m2  {t:14s} {c:10s} #{no:5d} kind {k:2d} {col} at {p.round(2)} facing {n.round(1)}')
    if seen[c, t, k] <= 2 and len(V) < 48: e = p + n * .8 + np.array([.15, .25, .15]); V[f's{len(V):02d}'] = dict(eye=e.tolist(), look=p.tolist(), evening=.2, water=-30.0, wet=-14.0, fov=50)
if len(sys.argv) > 1: json.dump(V, open(sys.argv[1], 'w'))
