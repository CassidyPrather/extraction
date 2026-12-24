"""What is held up by nothing? Joins every piece of the town to whatever it touches or passes through, and lists what never reaches the ground.
cd tools && python3 adrift.py [reach in m] [views_out.json]        reads what town.py last built (../build/cache)"""
import json, pickle, sys
import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh
from town import CHUNKS, WEED

reach = float(sys.argv[1]) if len(sys.argv) > 1 else .02
T, piece, info, kind = [], [], [], []
for c in CHUNKS:
    m = pickle.load(open(f'../build/cache/{c}.mesh', 'rb'))[1]; tag = [''] * len(m.P)
    for t, a, b in m.tags:
        for i in range(a, b): tag[i] = tag[i] or t
    for i, P in enumerate(m.P):
        if m.K[i][0] == WEED or not len(P): continue
        T.append(np.asarray(P, 'f4')); piece.append(np.full(len(P), len(info))); info.append((c, tag[i], m.K[i][0])); kind.append(c in ('ground', 'meadow', 'shore'))
T, piece, kind = np.concatenate(T), np.concatenate(piece), np.array(kind); n = len(info)
s = rs.EmbreeScene(); TriangleMesh(s, T); A, B = [], []
def cast(o, d, L, who):                                       # through up to four surfaces along the way
    o, d = o.astype('f4'), d.astype('f4'); at = np.zeros(len(o), 'f4')
    for _ in range(4):
        r = s.run(o + d * at[:, None], d, output=1); hit = (r['primID'] >= 0) & (at + r['tfar'] <= L)
        if not hit.any(): return
        o, d, at, L, who, p = o[hit], d[hit], at[hit] + r['tfar'][hit] + 1e-4, L[hit], who[hit], piece[r['primID'][hit]]; new = p != who; A.append(who[new]); B.append(p[new])
for a, b in ((0, 1), (1, 2), (2, 0)):                         # along every edge, and a little past its ends
    d = T[:, b] - T[:, a]; L = np.linalg.norm(d, axis=1); ok = L > 1e-6; u = d[ok] / L[ok, None]; cast(T[ok, a] - u * reach, u, L[ok] + 2 * reach, piece[ok])
mid = T.mean(1); g = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); L = np.linalg.norm(g, axis=1); ok = L > 1e-9; u = g[ok] / L[ok, None]
for P in (mid[ok], T[ok, 0] * .9 + mid[ok] * .1, T[ok, 1] * .9 + mid[ok] * .1, T[ok, 2] * .9 + mid[ok] * .1): cast(P - u * reach, u, np.full(len(u), 2 * reach, 'f4'), piece[ok])     # and either side of every face
A, B = np.concatenate(A), np.concatenate(B); _, lab = connected_components(coo_matrix((np.ones(len(A), 'i1'), (A, B)), (n, n)), False)
held = np.zeros(lab.max() + 1, bool); held[lab[kind]] = True; loose = np.nonzero(~held)[0]; out = []
lo = np.full((n, 3), 1e9); hi = -lo; np.minimum.at(lo, piece, T.min(1)); np.maximum.at(hi, piece, T.max(1))
order = np.argsort(lab, kind='stable'); starts = np.searchsorted(lab[order], np.arange(len(held) + 1))
for l in loose:
    q = order[starts[l]:starts[l + 1]]; a, b = lo[q].min(0), hi[q].max(0); out.append((np.linalg.norm(b - a), len(q), info[q[0]], a, b))
print(f'{n} pieces, {len(loose)} groups held up by nothing'); out.sort(key=lambda o: -o[0]); seen, V = {}, {}
for size, k, (c, t, kd), a, b in out:
    key = (c, t, round(size, 1)); seen[key] = seen.get(key, 0) + 1
    if seen[key] > 1 or len(V) >= 60: continue
    x = (a + b) / 2; print(f'{len(V):3d} {c:10s} {t:12s} kind {kd:4.0f}  {size:5.2f} m, {k:3d} pieces at {x.round(2)}'); e = x + np.array([.8, .5, .9]) * max(size * 1.2, .35)
    V[f'v{len(V):02d}'] = dict(eye=e.tolist(), look=x.tolist(), evening=.2, water=-30.0, wet=-14.0, fov=55)
if len(sys.argv) > 2: json.dump(V, open(sys.argv[2], 'w'))
