"""What the town is made of, for the ear: which fifth of a foot of it is wood, iron, cloth or glass. Anything else is stone.
python3 stuff.py (from tools/, after a build of the town) -> build/stuff.bin"""
import pickle, sys, os, numpy as np
from kit import WOOD, DEAD, PAINT, METAL, CLOTH, LAID, GLASS, GLOW, WEED, GROUND
S, LO, N = .16, np.array([-60., -30., -105.]), (750, 300, 1044)          # as in World.made()
KIND = {WOOD: 0, DEAD: 0, PAINT: 0, METAL: 1, CLOTH: 2, LAID: 2, GLASS: 3, GLOW: 3}
def dots(P, h=.07):
    """Points about h apart all over some triangles, and how much of a triangle each stands for."""
    a = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2; e = np.linalg.norm(P - P[:, [1, 2, 0]], axis=2).max(1); n = np.clip(np.ceil(e / h), 1, 200).astype(int); out = []
    for k in np.unique(n):
        i, j = np.meshgrid(np.arange(k), np.arange(k), indexing='ij'); t = i + j < k; u, v = (i[t] + 1 / 3) / k, (j[t] + 1 / 3) / k; q = P[n == k]
        for c in range(0, len(q), 20000): w = q[c:c + 20000]; out.append(((w[:, :1] + (w[:, 1:2] - w[:, :1]) * u[None, :, None] + (w[:, 2:] - w[:, :1]) * v[None, :, None]).reshape(-1, 3), np.repeat(a[n == k][c:c + 20000] / len(u), len(u))))
    return (np.concatenate([o[0] for o in out]), np.concatenate([o[1] for o in out])) if out else (np.zeros((0, 3)), np.zeros(0))
def key(p):
    q = np.floor((p - LO) / S).astype(int); ok = ((q >= 0) & (q < N)).all(1); return (q[:, 0] * N[2] + q[:, 2]) * N[1] + q[:, 1], ok
if __name__ == '__main__':
    d = '../build/cache/'; ks, ws, cs = [], [], []; rest = []
    for f in sorted(os.listdir(d)):
        if not f.endswith('.mesh'): continue
        m = pickle.load(open(d + f, 'rb'))[1]; P = np.concatenate([np.asarray(p, 'f4') for p in m.P]); m.P = [np.empty((len(p), 0)) for p in m.P]; K = np.concatenate([np.broadcast_to(np.asarray(k), (len(p),)) if np.ndim(k) < 2 else np.asarray(k)[:, 0] for k, p in zip(m.K, m.P)]) if isinstance(m.K, list) else m.K
        in_ = ((P > LO) & (P < LO + np.array(N) * S)).all((1, 2)); P, K = P[in_], K[in_]
        for k in KIND:
            t = K == k
            for a in np.array_split(np.flatnonzero(t), 1 + t.sum() // 60000):          # added up as it goes: all the points at once would take nine gigabytes
                if len(a): p, w = dots(P[a]); q, ok = key(p); q, at = np.unique(q[ok], return_inverse=True); ks.append(q); ws.append(np.bincount(at, w[ok], len(q))); cs.append(np.full(len(q), KIND[k], 'i1'))
        t = ~np.isin(K, [*KIND, WEED, GROUND]); rest.append(P[t]); print(f, len(P), end='  ', flush=True) if '-v' in sys.argv else None
    k, w, c = np.concatenate(ks), np.concatenate(ws), np.concatenate(cs); u, at = np.unique(k, return_inverse=True); much = np.stack([np.bincount(at, w * (c == i), len(u)) for i in range(5)], 1)
    for P in rest:
        if not len(P): continue
        near = np.isin(key(P.reshape(-1, 3))[0].reshape(-1, 3), u).any(1) | (np.ptp(P, 1).max(1) > S); P = P[near]
        for a in range(0, len(P), 60000): p, w = dots(P[a:a + 60000]); q, ok = key(p); i = np.clip(np.searchsorted(u, q), 0, len(u) - 1); ok &= u[i] == q; much[:, 4] += np.bincount(i[ok], w[ok], len(u))
    b = much.argmax(1); t = (b < 4) & (much.sum(1) > 3e-4); out = (u[t] * 8 + b[t]).astype('<i4'); out.tofile('../build/stuff.bin'); print('\nstuff', len(out), np.bincount(b[t]))
