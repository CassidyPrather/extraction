"""Where do two pieces of one surface meet without sharing their corners? Bent or thinned, a hair of daylight opens between them.
cd tools && python3 cracks.py h_upper civic ...        builds those chunks and lists the edges with a stranger's corner beside them, .4 to 8 mm off."""
import sys
import numpy as np
from scipy.spatial import cKDTree
import town

def look(c):
    m = town.CHUNKS[c](); keep = [i for i, k in enumerate(m.K) if k[0] in (town.PLASTER, town.STONE, 12) and np.ptp(m.P[i].reshape(-1, 3), 0).max() > (.02 if k[0] == town.PLASTER else .8)]
    T = np.concatenate([m.P[i] for i in keep]); N = np.concatenate([m.N[i].mean(1) for i in keep]); K = np.concatenate([np.full(len(m.P[i]), m.K[i][0]) for i in keep])
    A = T.reshape(-1, 3); B = T[:, [1, 2, 0]].reshape(-1, 3); NN = np.repeat(N, 3, 0); KK = np.repeat(K, 3)
    key = lambda q: np.round(q * 4000).astype(np.int64); a, b = key(A), key(B); swap = (a[:, 0] > b[:, 0]) | ((a[:, 0] == b[:, 0]) & ((a[:, 1] > b[:, 1]) | ((a[:, 1] == b[:, 1]) & (a[:, 2] > b[:, 2]))))
    e = np.where(swap[:, None], np.hstack([b, a]), np.hstack([a, b])); _, inv, n = np.unique(e, axis=0, return_inverse=True, return_counts=True); lone = n[inv.ravel()] == 1          # nobody on the other side of it
    A, B, NN, KK = A[lone], B[lone], NN[lone], KK[lone]; L = np.linalg.norm(B - A, axis=1); ok = L > .06; A, B, NN, KK, L = A[ok], B[ok], NN[ok], KK[ok], L[ok]
    V = np.concatenate([A, B]); VN = np.concatenate([NN, NN]); VK = np.concatenate([KK, KK]); tree = cKDTree(V); out = []
    for i, near in enumerate(tree.query_ball_point((A + B) / 2, L / 2 + .01)):
        near = np.array(near, int); d = (B[i] - A[i]) / L[i]; t = (V[near] - A[i]) @ d; off = np.linalg.norm(V[near] - A[i] - t[:, None] * d, axis=1)
        q = (t > .02) & (t < L[i] - .02) & (off > .0004) & (off < .008) & (VN[near] @ NN[i] > .9) & (VK[near] == KK[i])
        if q.any(): j = near[q][np.argmax(off[q])]; out.append((*V[j], off[q].max() * 1000, L[i], KK[i]))
    out = np.array(out).reshape(-1, 6); print(f'{c}: {len(out)} of {len(A)} loose edges'); seen = []
    for r in out[np.argsort(-out[:, 3])]:
        if all(np.linalg.norm(r[:3] - s[:3]) > 1.2 for s in seen): seen.append(r)
    for r in seen[:14]: print('   at %6.1f %6.1f %6.1f   %.1f mm, edge %.2f m, kind %d' % tuple(r))
for c in sys.argv[1:]: look(c)
