"""Where can you see through a seam? Aims at every edge from a metre off, straight at it and a centimetre to each side: a hit on both sides and none in the middle is a hair of daylight, a dotted line in a headset.
cd tools && [CACHE=../build/whence] python3 seams.py [chunk ...]          reads what town.py last built; says which source line laid it, if whence.py did
           python3 seams.py --drawn [part ...]          the same for what is really drawn from near by, after thin.py"""
import os, pickle, sys
import numpy as np
from town import CHUNKS, CLOTH, METAL, TILE, WEED
import thin
from stands import scene

C = os.environ.get('CACHE', '../build/cache'); rng = np.random.default_rng(2); total = 0; DRAWN = '--drawn' in sys.argv; LEAST, SHOW = .29, 24; names = [a for a in sys.argv[1:] if a[0] != '-']

def built():
    for c in names or [c for c in CHUNKS if c not in ('meadow', 'shore', 'ground')]:
        m = pickle.load(open(f'{C}/{c}.mesh', 'rb'))[1]; by = pickle.load(open(f'{C}/{c}.by', 'rb')) if os.path.exists(f'{C}/{c}.by') else [''] * len(m.P); tag = np.array([c] * len(m.P), object)
        for t, a, b in m.tags: tag[a:b] = t
        keep = [i for i in range(len(m.P)) if len(m.P[i]) and m.K[i][0] != WEED]; each = lambda f: np.concatenate([np.full(len(m.P[i]), f(i)) for i in keep])
        yield c, np.concatenate([np.asarray(m.P[i], float) for i in keep]), np.concatenate([np.asarray(m.N[i], float).mean(1) for i in keep]), each(lambda i: m.K[i][0]), each(lambda i: i), lambda i: (by[i].split(' ')[0] or tag[i], tag[i])

def drawn():
    h, b = thin.read('../build/town_thin.bin'); f = open('../build/town_thin.bin', 'rb')
    whole = {}
    for k, e in h['parts'].items():
        if '~' in k or k.startswith(('lite', 'cast', 'meadow', 'shore', 'ground')) or names and not k.startswith(tuple(names)): continue
        get = lambda q, t, w: (f.seek(b + e[q][0]), np.frombuffer(f.read(e[q][1]), t).reshape(-1, w))[1]
        p, n, i, u = get('p', '<f4', 3).astype(float), get('n', '<f4', 3), get('i', '<i4', 3), get('uv2', '<f4', 2); K = np.floor(u[i[:, 0], 0] + .5); i, K = i[K != WEED], K[K != WEED]
        whole.setdefault(k.split('.')[0], []).append((p[i], n[i].mean(1), K))
    for k, l in whole.items(): T, M, K = (np.concatenate(q) for q in zip(*l)); yield k, T, M, K, (np.round(T.mean(1) / 1.5) @ (1, 1000, 1000000)).astype(int), lambda q: ('', '')

for c, T, M, K, who, name in (drawn if DRAWN else built)():
    N = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); N /= np.linalg.norm(N, axis=1)[:, None] + 1e-12
    N *= np.sign((N * M).sum(1))[:, None]; s = scene(T.astype('f4'))
    A, B = T.reshape(-1, 3), T[:, [1, 2, 0]].reshape(-1, 3); L = np.linalg.norm(B - A, axis=1); f = np.repeat(np.arange(len(T)), 3); ok = (L > .05) & ~np.isin(K[f], (TILE, CLOTH, METAL)); A, B, L, f = A[ok], B[ok], L[ok], f[ok]
    away = np.cross((B - A) / L[:, None], N[f]); mid = T[f].mean(1); away *= np.sign(((A - mid) * away).sum(1))[:, None]          # out past the edge
    found = {}
    for trial in range(10):
        p = A + (B - A) * rng.uniform(.05, .95, len(A))[:, None]; look = N[f] + away * rng.uniform(-.2, 1.1, len(A))[:, None] + (B - A) / L[:, None] * rng.uniform(-.5, .5, len(A))[:, None]; look /= np.linalg.norm(look, axis=1)[:, None]; side = np.cross(look, (B - A) / L[:, None]); side /= np.linalg.norm(side, axis=1)[:, None]
        def depth(off): q = p + side * off[:, None]; return s.run((q + look * 1.0).astype('f4'), (-look).astype('f4'), query='DISTANCE') - 1.0
        o = np.ones(len(A)); l, r = depth(o * .006), depth(o * -.006); good = (np.abs(l) < .012) & (np.abs(r) < .012); idx = np.flatnonzero(good)
        p, look, side = p[idx], look[idx], side[idx]; wide = sum((depth(np.full(len(idx), e)) > .03) * .15 for e in np.arange(-.0060, .0060, .00015))          # mm of it
        for k, w in zip(idx[wide > LEAST], wide[wide > LEAST]): found.setdefault((who[f[k]], int(K[f[k]])), []).append((w, (A[k] + B[k]) / 2))
    print(f'{c}: {len(found)} pieces with a seam you can see through'); total += len(found); lines = {}
    for i, l in found.items(): lines.setdefault((name(i[0]) if not DRAWN else ('', str(np.round(l[0][1] / 6).astype(int)))) + (i[1],), []).append((len(l), *max(l, key=lambda q: q[0])))
    for (b, t, k), l in sorted(lines.items(), key=lambda q: -max(x[1] for x in q[1]) * (q[0][2] != 3))[:SHOW]: w, p = max(l, key=lambda x: x[1])[1:]; print(f'   {w:4.1f} mm  {b:18s} {t:18s} {sum(x[0] for x in l):4d} looks at {len(l):3d} pieces, kind {k:2d}, as at {p.round(2)}')
print(total)
