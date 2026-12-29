"""Finds sheets that face the wrong way: seen from the open air you look at the back of a face, and that isn't drawn, so you see through it.
inside_out.py compares neighbours in a piece; a plate that is all upside down agrees with itself.
python3 see_through.py [chunk ...]"""
import sys, pickle, numpy as np
from kit import *
from stands import scene
from town import CHUNKS, HALLS
names = sys.argv[1:] or [c for c in CHUNKS if c not in ('meadow', 'shore')]; T, own, M = [], [], {}
for c in CHUNKS:
    if c in ('meadow', 'shore'): continue
    m = M[c] = pickle.load(open(f'../build/cache/{c}.mesh', 'rb'))[1]
    for i, (P, k) in enumerate(zip(m.P, m.K)):
        if len(P) and k[0] != WEED: T.append(np.asarray(P, 'f4')); own += [(list(CHUNKS).index(c), i)] * len(P)
T = np.concatenate(T); own = np.array(own); s = scene(T); RAYS = 20; q = (np.arange(RAYS) + .5) / RAYS; r, a = np.sqrt(q), np.arange(RAYS) * 2.399963
for c in names:
    m = M[c]; seen = {}; ci = list(CHUNKS).index(c); tag = np.full(len(m.P), -1)
    for j, (_, i0, i1) in sorted(enumerate(m.tags), key=lambda t: t[1][1] - t[1][2]): tag[i0:i1] = j
    ids = [i for i in range(len(m.P)) if len(m.P[i]) and int(m.K[i][0]) not in (WEED, CLOTH, GLASS, GLOW, GROUND, LAID)]; P = np.concatenate([m.P[i] for i in ids]); N = np.concatenate([m.N[i] for i in ids]).sum(1); I = np.repeat(ids, [len(m.P[i]) for i in ids])
    A = np.linalg.norm(np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]), axis=1) / 2; ok = A > 2e-5; P, N, I, A = P[ok], N[ok], I[ok], A[ok]; n = np.cross(P[:, 1] - P[:, 0], P[:, 2] - P[:, 0]); n = n / np.linalg.norm(n, axis=1, keepdims=True); n[(n * N).sum(1) < 0] *= -1          # as kit.finish will wind them
    _, w, k = np.unique(np.sort((np.round(P * 2e3).astype(np.int64) @ (1, 1 << 20, 1 << 40)), axis=1), axis=0, return_inverse=True, return_counts=True); one = k[w.reshape(-1)] == 1; P, N, I, A, n = P[one], N[one], I[one], A[one], n[one]          # what has a face each way in the same place is as it should be
    u = norm(np.cross(n, np.where(np.abs(n[:, :1]) > .9, [[0, 1., 0]], [[1., 0, 0]]))); v = np.cross(n, u); mid = P.mean(1); open_ = np.zeros(len(P)); held = np.zeros(len(P))
    for r_, a_, h in zip(r, a, np.sqrt(1 - q)):
        d = (u * r_ * np.cos(a_) + v * r_ * np.sin(a_) - n * h).astype('f4'); f = s.run((mid - n * 2e-4).astype('f4'), d, output=1); open_ += (f['primID'] < 0) & (d[:, 1] > .1)          # from the back out, and up: under the street there is nothing at all
    bad = np.flatnonzero(open_ > RAYS * .25)
    for i in bad: seen.setdefault((m.tags[tag[I[i]]][0] if tag[I[i]] >= 0 else '-', int(I[i])), []).append(i)
    print(f'{c}: {len(bad)} of {len(P)}', flush=True); seen = {k: l for k, l in seen.items() if A[l].sum() > 1.5e-3}
    for (t, i), l in sorted(seen.items(), key=lambda q: -A[q[1]].sum())[:14]: j = l[int(np.argmax(A[l]))]; print('   ', t, 'piece', i, 'kind', int(m.K[i][0]), 'faces %d of %d' % (len(l), len(m.P[i])), 'area %.4f' % A[l].sum(), 'at', mid[j].round(2))
