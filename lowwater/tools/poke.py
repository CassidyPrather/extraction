"""Finds sheets that whatever they lie on comes through: one piece in front of another nearly everywhere, and behind it in a few places.
A bent wall and the paint on it follow the same curve, but not if they are cut into different triangles.
python3 poke.py [chunk ...]"""
import sys, glob, pickle, os
import numpy as np
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh
from kit import *
here = os.path.dirname(os.path.abspath(__file__)); cache = os.environ.get('CACHE', here + '/../build/cache'); names = sys.argv[1:] or sorted(os.path.basename(f)[:-5] for f in glob.glob(cache + '/*.mesh'))
rng = np.random.default_rng(1); FAR = .035
for name in names:
    m = pickle.load(open(f'{cache}/{name}.mesh', 'rb'))[1]; T = np.concatenate(m.P); N = np.concatenate(m.N).mean(1); K = np.concatenate(m.K); C = np.concatenate(m.C).mean(1); I = np.repeat(np.arange(len(m.P)), [len(p) for p in m.P])
    ok = (K != WEED) & (K != TILE) & (K != CLOTH); T, N, I, C = T[ok], N[ok], I[ok], C[ok]; N = norm(N)
    area = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2
    s = rs.EmbreeScene(); TriangleMesh(s, T.astype('f4'))
    n = np.minimum(np.ceil(area / .0016), 4000).astype(int); n[area < 2e-4] = 0; f = np.repeat(np.arange(len(T)), n); u = rng.random((len(f), 2)); flip = u.sum(1) > 1; u[flip] = 1 - u[flip]
    p = T[f, 0] + (T[f, 1] - T[f, 0]) * u[:, :1] + (T[f, 2] - T[f, 0]) * u[:, 1:]
    h = s.run((p - N[f] * 1e-4).astype('f4'), (-N[f]).astype('f4'), output=1); g = h['primID']; hit = (g >= 0) & (h['tfar'] < FAR); hit[hit] &= (I[g[hit]] != I[f[hit]]) & ((N[g[hit]] * N[f[hit]]).sum(1) > .985) & (np.abs(C[g[hit]] - C[f[hit]]).max(1) > .05)          # of another colour: what lies just under each point, facing the same way
    w = np.flatnonzero(hit); hit[w[s.run((p[w] + N[f[w]] * .002).astype('f4'), N[f[w]].astype('f4'), output=1)['tfar'] < .12]] = False          # and with some air in front, so that it can be seen
    if not hit.any(): print(f'{name}: nothing laid on anything'); continue
    a, b, q, d = I[f[hit]], I[g[hit]], p[hit], h['tfar'][hit]; lo, hi = np.minimum(a, b), np.maximum(a, b); key = lo * (I.max() + 1) + hi; up = a == lo
    U, inv = np.unique(key, return_inverse=True); all_ = np.bincount(inv); front = np.bincount(inv, up); least = np.minimum(front, all_ - front); share = least / all_; bad = np.flatnonzero((least >= 5) & (share < .3) & (least * .0016 > .004))
    tag = np.full(len(m.P), -1)
    for j, (_, i0, i1) in sorted(enumerate(m.tags), key=lambda t: t[1][1] - t[1][2]): tag[i0:i1] = j
    print(f'{name}: {len(bad)} of {len(U)} pairs, {least[bad].sum() * .0016:.2f} m2', flush=True)
    by = {}
    for w in bad: i, j = divmod(U[w], I.max() + 1); k = tuple(sorted((int(m.K[i][0]), int(m.K[j][0])))); by[k] = by.get(k, 0) + least[w] * .0016
    print('    by kinds', {k: round(float(v), 2) for k, v in sorted(by.items(), key=lambda q: -q[1])})
    for w in bad[np.argsort(-least[bad])][:int(os.environ.get('SHOW', 6))]:
        at = np.flatnonzero(inv == w); less = front[w] * 2 < all_[w]; at = at[up[at] == less]; i, j = divmod(U[w], I.max() + 1); print('   ', m.tags[tag[i]][0] if tag[i] >= 0 else '-', 'pieces', i, j, 'kinds', int(m.K[i][0]), int(m.K[j][0]), 'through %.3f m2 (%.0f%%)' % (least[w] * .0016, share[w] * 100), 'by up to %.0f mm' % (d[at].max() * 1000), 'near', q[at[0]].round(2))
