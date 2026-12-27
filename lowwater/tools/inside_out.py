"""Finds faces that point the wrong way: where two faces meet along an edge they must run along it in opposite directions.
The usual cause is a normal guessed from the middle of a thing that has a hollow in it.
python3 inside_out.py [chunk ...]"""
import sys, glob, pickle, os
import numpy as np
from kit import *
here = os.path.dirname(os.path.abspath(__file__)); names = sys.argv[1:] or sorted(os.path.basename(f)[:-5] for f in glob.glob(here + '/../build/cache/*.mesh'))
for name in names:
    m = pickle.load(open(f'{here}/../build/cache/{name}.mesh', 'rb'))[1]; T = np.concatenate(m.P); N = np.concatenate(m.N); K = np.concatenate(m.K); turn = (np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]) * N.sum(1)).sum(1) < 0; T[turn] = T[turn][:, ::-1];          # as kit.finish will wind them
    I = np.repeat(np.arange(len(m.P)), [len(p) for p in m.P])
    ok = (K != WEED) & (K != CLOTH) & (K != GLASS); T, K, I = T[ok], K[ok], I[ok]
    _, v = np.unique(np.round(T.reshape(-1, 3) / 2e-4).astype(np.int64), axis=0, return_inverse=True); F = v.reshape(-1, 3); fine = (F[:, 0] != F[:, 1]) & (F[:, 1] != F[:, 2]) & (F[:, 2] != F[:, 0]); F, T, K, I = F[fine], T[fine], K[fine], I[fine]
    n = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); area = np.linalg.norm(n, axis=1) / 2
    if not len(F): continue
    e = np.concatenate([F[:, [0, 1]], F[:, [1, 2]], F[:, [2, 0]]]); f = np.tile(np.arange(len(F)), 3); lo, hi = e.min(1), e.max(1); key = lo * (F.max() + 1) + hi; way = e[:, 0] < e[:, 1]
    o = np.argsort(key, kind='stable'); k = key[o]; s = np.r_[True, k[1:] != k[:-1]]; run = np.cumsum(s) - 1; cnt = np.bincount(run); two = np.flatnonzero(cnt == 2); at = np.flatnonzero(s)[two]          # edges with just two faces
    a, b = o[at], o[at + 1]; fa, fb = f[a], f[b]; one = I[fa] == I[fb]; a, b, fa, fb = a[one], b[one], fa[one], fb[one]; same = way[a] == way[b]          # only within one piece: two that merely touch say nothing
   
    bad = np.bincount(np.r_[fa[same], fb[same]], minlength=len(F)); good = np.bincount(np.r_[fa[~same], fb[~same]], minlength=len(F)); w = np.flatnonzero((bad > good) & (area > 2e-5))
    tag = np.full(len(m.P), -1)
    for j, (_, i0, i1) in sorted(enumerate(m.tags), key=lambda t: t[1][1] - t[1][2]): tag[i0:i1] = j
    seen = {}
    for i in w: seen.setdefault((m.tags[tag[I[i]]][0] if tag[I[i]] >= 0 else '-', int(K[i])), []).append(i)
    print(f'{name}: {len(w)} of {len(F)}')
    for (t, kind), l in sorted(seen.items(), key=lambda q: -len(q[1]))[:12]: j = l[int(np.argmax(area[l]))]; print('   ', t, 'kind', kind, 'faces', len(l), 'area %.4f' % area[l].sum(), 'biggest', T[j].mean(0).round(2), '%.4f' % area[j])
