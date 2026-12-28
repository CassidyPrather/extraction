"""What lies in exactly the plane of something else? Two faces one behind the other within half a millimetre, facing the same way, with nothing before them: the picture can't decide which to show.
cd tools && python3 flicker.py [gap in m] [views_out.json]        reads what town.py last built (../build/cache); after whence.py, with CACHE=../build/whence, names the lines too"""
import json, os, pickle, sys
import numpy as np
from town import CHUNKS
from stands import WEED, scene

at = os.environ.get('CACHE', '../build/cache'); gap = float(sys.argv[1]) if len(sys.argv) > 1 else .0005; T, N, C, piece, info = [], [], [], [], []
for c in CHUNKS:
    if c in ('shore', 'meadow'): continue
    m = pickle.load(open(f'{at}/{c}.mesh', 'rb'))[1]; by = pickle.load(open(f'{at}/{c}.by', 'rb')) if os.path.exists(f'{at}/{c}.by') else [''] * len(m.P); tag = [''] * len(m.P); size = [10 ** 9] * len(m.P)
    for t, a, b in m.tags:
        for i in range(a, b):
            if b - a < size[i]: tag[i], size[i] = t, b - a
    for i, P in enumerate(m.P):
        if not len(P) or m.K[i][0] == WEED: continue
        T.append(np.asarray(P, 'f4')); N.append(np.asarray(m.N[i], 'f4').mean(1)); C.append(np.asarray(m.C[i], 'f4').mean(1)); piece.append(np.full(len(P), len(info))); info.append((c, tag[i], int(m.K[i][0]), by[i], i))
T, N, C, piece = map(np.concatenate, (T, N, C, piece)); G = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); area = np.linalg.norm(G, axis=1) / 2; G /= np.maximum(area * 2, 1e-12)[:, None]; G *= np.where((G * N).sum(1) < 0, -1, 1)[:, None]
sc = scene(T); rng = np.random.default_rng(5); found = {}
def cast(o, d): r = sc.run(o.astype('f4'), d.astype('f4'), output=1); return r['primID'], r['tfar']
for lo in range(0, len(T), 1000000):
    f = np.arange(lo, min(lo + 1000000, len(T))); f = f[area[f] > 2e-6]; k = np.clip((area[f] / 4e-4).astype(int), 1, 60); f = np.repeat(f, k); a = area[f] / np.repeat(k, k)
    u, v = np.sqrt(rng.random(len(f)))[:, None], rng.random(len(f))[:, None]; p = T[f, 0] * (1 - u) + T[f, 1] * u * (1 - v) + T[f, 2] * u * v; n = G[f]
    h, t = cast(p + n * .004, -n); x = np.flatnonzero((h >= 0) & (h != f) & (piece[h] != piece[f]) & (abs(t - .004) < gap) & ((G[h] * n).sum(1) > .9995))          # another face where this one is
    clear = np.zeros(len(x), bool)
    for _ in range(4): d = rng.normal(size=(len(x), 3)); d = d / np.linalg.norm(d, axis=1)[:, None] * .9 + n[x]; d /= np.linalg.norm(d, axis=1)[:, None]; g, s = cast(p[x] + n[x] * .002, d); clear |= (g < 0) | (s > .35)          # and room for an eye
    for i in x[clear]:
        e = piece[f[i]], piece[h[i]]; e = min(e), max(e); q = found.setdefault(e, [0., 0., None, None]); q[0] += a[i]; q[1] += a[i] * (1. if info[e[0]][2] != info[e[1]][2] else min(1., abs(C[f[i]] - C[h[i]]).max() * 6)); q[2], q[3] = p[i], n[i]
L = sorted(found.items(), key=lambda q: -q[1][1]); L = [q for q in L if q[1][1] > 2e-4]; print(len(info), 'pieces,', len(L), 'pairs in one plane'); V, seen = {}, {}
for (i, j), (a, w, p, n) in L:
    k = tuple(sorted((info[i][3] or str(info[i][:3]), info[j][3] or str(info[j][:3])))); seen[k] = seen.get(k, 0) + 1
    if seen[k] <= 1: print(f'{a * 1e4:8.0f} cm2 ({w * 1e4:6.0f})  {info[i]} and {info[j]} at {p.round(2)} facing {n.round(1)}')
    if seen[k] <= 1 and len(V) < 48: e = p + n * .8 + np.array([.15, .25, .15]); V[f'f{len(V):02d}'] = dict(eye=e.tolist(), look=p.tolist(), evening=.2, water=-30.0, wet=-14.0, fov=50)
if len(sys.argv) > 2: json.dump(V, open(sys.argv[2], 'w'))
print(len(seen), 'kinds of pair')
