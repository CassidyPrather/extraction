"""What is pushed through something else? For each named thing, every edge of it that goes in at one face of another thing or wall, and how far.
cd tools && python3 clash.py [least depth in m] [views_out.json]        reads what town.py last built (../build/cache). Things rest a little in what they stand on, and some are built in: use your eyes"""
import json, pickle, sys
import numpy as np
from town import CHUNKS
from stands import WEED, scene

least = float(sys.argv[1]) if len(sys.argv) > 1 else .03; T, N, piece, own, items = [], [], [], [], [('?', 'wall or floor')]; n = 0
for c in CHUNKS:
    if c in ('shore', 'meadow'): continue
    m = pickle.load(open(f'../build/cache/{c}.mesh', 'rb'))[1]; tag = np.zeros(len(m.P), int); size = np.full(len(m.P), 10 ** 9)
    for t, a, b in m.tags:
        if t.startswith(('house', 'shades')) or b <= a: continue
        items.append((c, t)); s = np.arange(a, b); s = s[size[s] > b - a]; tag[s] = len(items) - 1; size[s] = b - a          # the innermost name
    for i, P in enumerate(m.P):
        if len(P) and m.K[i][0] != WEED: T.append(np.asarray(P, 'f4')); N.append(np.asarray(m.N[i], 'f4').mean(1)); own.append(np.full(len(P), tag[i])); piece.append(np.full(len(P), n + i))
    n += len(m.P)
T, N, own, piece = np.concatenate(T), np.concatenate(N), np.concatenate(own), np.concatenate(piece); sc = scene(T); found = {}
q = np.flatnonzero(own > 0)
for a, b in ((0, 1), (1, 2), (2, 0)):
    for s in (1, -1):                                         # from either end: a face met from outside, and what is left of the edge lies within
        o, e = (T[q, a], T[q, b]) if s > 0 else (T[q, b], T[q, a]); d = e - o; L = np.linalg.norm(d, axis=1); ok = L > .004; o, d, L, w = o[ok], d[ok] / L[ok, None], L[ok], own[q][ok]; at = np.zeros(len(o), 'f4')
        for _ in range(6):
            r = sc.run((o + d * at[:, None]).astype('f4'), d.astype('f4'), output=1); h = r['primID']; at = at + r['tfar'] + 1e-4; hit = (h >= 0) & (at < L)
            o, d, L, w, h, at = o[hit], d[hit], L[hit], w[hit], h[hit], at[hit]
            if not len(o): break
            x = (own[h] != w) & ((N[h] * d).sum(1) < -.1)
            for i in np.flatnonzero(x):
                into = (L[i] - at[i]) * -float(N[h[i]] @ d[i]); k = (w[i], own[h[i]], piece[h[i]] if own[h[i]] == 0 else -1); f = found.setdefault(k, [0, 0, None]); f[0] += 1
                if into > f[1]: f[1:] = into, o[i] + d[i] * at[i]
out = sorted(((v[1], v[0], items[k[0]], items[k[1]], v[2]) for k, v in found.items() if v[1] > least and v[0] > 2), key=lambda r: (r[2][1], r[3][1], -r[0])); V, seen = {}, {}
print(len(out), 'to look at')
for dep, k, a, b, p in out:
    seen[a[1], b[1]] = seen.get((a[1], b[1]), 0) + 1
    if seen[a[1], b[1]] <= 4: print(f'{dep * 1000:5.0f} mm x{k:4d}  {a[1]:13s} in {b[1]:13s} {a[0]:9s} {p.round(2)}')
    if seen[a[1], b[1]] == 1: V[f'{a[1]}_{b[1]}'.replace(' ', '_')] = dict(eye=(p + np.array([.8, .5, .9])).tolist(), look=p.tolist(), evening=.2, water=-30.0, wet=-14.0, fov=55)
if len(sys.argv) > 2: json.dump(V, open(sys.argv[2], 'w'))
