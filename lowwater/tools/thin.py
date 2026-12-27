"""python3 thin.py ../build/town.bin ../build/town_thin.bin     What is baked, cut into blocks and drawn with as few triangles as will do.

A triangle goes only where shape, colour and baked light stay as they were. Each block then gets versions for further
off, each with the size of its worst mistake in metres, so the game can pick the one whose mistakes are under a pixel or two."""
import ctypes, json, math, struct, sys, time
from multiprocessing import Pool
import numpy as np
from embreex.rtcore_scene import EmbreeScene
from embreex.mesh_construction import TriangleMesh
from scipy.sparse import coo_matrix
from scipy.spatial import cKDTree
from scipy.sparse.csgraph import connected_components
import meshoptimizer as mo
from meshoptimizer import simplifier

TILE, WEED = 4, 6
LEAVES = [1, 1, 1, .85, .6, .42, .28, .15, .06]             # leaves can't be merged: a tree further off has fewer
STEPS = [.0022, .008, .02, .045, .1, .22, .5, 1.1, 2.5]
OPT = mo.SIMPLIFY_ERROR_ABSOLUTE


def read(path):
    f = open(path, 'rb'); n = struct.unpack('<I', f.read(4))[0]; h = json.loads(f.read(n)); return h, 4 + n


V, Z = ctypes.c_void_p, ctypes.c_size_t
simplify = simplifier.lib.meshopt_simplifyWithAttributes; simplify.restype = Z          # the package forgets to say what the arguments are
simplify.argtypes = [V, V, Z, V, Z, Z, V, Z, V, Z, V, Z, ctypes.c_float, ctypes.c_uint, V]


def fewer(I, P, A, W, err, prune=False, edges=False, held=None):
    out, W = np.zeros(len(I), np.uint32), W.astype(np.float32)
    n = simplify(out.ctypes.data, I.ctypes.data, len(I), P.ctypes.data, len(P), 12, A.ctypes.data, A.shape[1] * 4, W.ctypes.data, len(W), None if held is None else held.ctypes.data, 0, err, OPT | (mo.SIMPLIFY_PRUNE if prune else 0) | (1 if edges else 0), None)
    return out[:n].copy()


def leaves(i, p):
    """How soon each leaf may go, 0 to 1: big ones stay longest, and otherwise it's chance."""
    T = i.reshape(-1, 3).astype(np.int64); _, l = connected_components(coo_matrix((np.ones(len(T) * 2), (np.r_[T[:, 0], T[:, 1]], np.r_[T[:, 1], T[:, 2]])), (len(p), len(p))), directed=False); l = l[T[:, 0]]
    _, l = np.unique(l, return_inverse=True); l = l.reshape(-1); area = np.bincount(l, np.linalg.norm(np.cross(p[T[:, 1]] - p[T[:, 0]], p[T[:, 2]] - p[T[:, 0]]), axis=1))
    r = np.argsort(np.argsort(-area * np.random.default_rng(5).uniform(.4, 1, len(area)))) / len(area); return r[l]


def delicate(i, p, kind):
    """Which triangles belong to something small, or finely made (1), and which to a detail on it (2)?"""
    T = i.reshape(-1, 3).astype(np.int64); q = np.unique(np.round(p * 1e4), axis=0, return_inverse=True)[1].reshape(-1)[T]; n = q.max() + 1
    _, l = connected_components(coo_matrix((np.ones(len(q) * 2), (np.r_[q[:, 0], q[:, 1]], np.r_[q[:, 1], q[:, 2]])), (n, n)), directed=False); l = l[q[:, 0]]; c = p[T]; m = l.max() + 1
    lo, hi = np.full((m, 3), 9e9), np.full((m, 3), -9e9); np.minimum.at(lo, l, c.min(1)); np.maximum.at(hi, l, c.max(1)); edge = np.bincount(l, np.linalg.norm(c - np.roll(c, 1, 1), axis=2).mean(1), m) / np.maximum(np.bincount(l, minlength=m), 1)
    k = np.floor(kind[T[:, 0]] + .5); far = np.linalg.norm(hi - lo, axis=1); return (((far < .5) | (edge < .035)).astype(int) + ((far < .2) & (edge < .02)))[l] * ~np.isin(k, (WEED, TILE))


def slender(i, p):
    """Which triangles belong to something as thin as a rope: from inside it the way out is near, both straight through and to one side."""
    T = i.reshape(-1, 3); c = p[T]; n = np.cross(c[:, 2] - c[:, 0], c[:, 1] - c[:, 0]); L = np.linalg.norm(n, axis=1, keepdims=True); n = n / np.maximum(L, 1e-12); g = c.mean(1)
    s = EmbreeScene(); TriangleMesh(s, c.astype(np.float32)); go = lambda o, d: s.run(o.astype(np.float32), d.astype(np.float32), query='DISTANCE')
    a = go(g - n * 4e-4, -n); mid = g - n * (np.minimum(a, .2) / 2)[:, None]; best = np.full(len(T), 9.)
    u = np.cross(n, np.where(np.abs(n[:, 1:2]) < .8, [[0., 1, 0]], [[1., 0, 0]])); u /= np.maximum(np.linalg.norm(u, axis=1, keepdims=True), 1e-9); v = np.cross(n, u)
    for k in range(6): d = u * math.cos(k * math.pi / 6) + v * math.sin(k * math.pi / 6); best = np.minimum(best, go(mid, d) + go(mid, -d))
    return (a < .10) & (best < .13)


def recorner(i, p, a, more):
    """A slab's top, simplified, may be left standing on the corners of its rounded rim, and is then shaded as if it were folded.
    Where a corner leans well away from its triangle and a point close by lies as the triangle does, it gets a copy of its own:
    the same place, that point's looks. `more` gathers the copies as (place, looks, lie)."""
    T = i.reshape(-1, 3).copy(); f = np.cross(p[T[:, 2]] - p[T[:, 0]], p[T[:, 1]] - p[T[:, 0]]); f /= np.linalg.norm(f, axis=1, keepdims=True) + 1e-12; n, kind = a[:, :3], np.floor(a[:, 9] + .5)
    bad = np.argwhere(np.einsum('ijk,ik->ij', n[T], f) < .93)
    if not len(bad): return i
    v = T[bad[:, 0], bad[:, 1]]; near = cKDTree(p).query(p[v], k=24, distance_upper_bound=.05)[1]; ok = near < len(p); near = np.where(ok, near, 0)
    fit = np.einsum('ijk,ik->ij', n[near], f[bad[:, 0]]); fit[~ok | (kind[near] != kind[v][:, None])] = -1; lies = fit > .97; use = lies.any(1)
    same = lies & (np.abs(a[near, 3:9] - a[v, None, 3:9]).max(2) < .22) & (np.abs(a[near, 10:] - a[v, None, 10:]).max(2) < .3)          # and is as light, or only its lie is borrowed
    for k in np.flatnonzero(use): b = int(near[k, lies[k].argmax()]); c = int(near[k, same[k].argmax()]) if same[k].any() else int(v[k]); T[bad[k, 0], bad[k, 1]] = len(p) + more.setdefault((int(v[k]), c, c if same[k].any() else b), len(more))
    return T.reshape(-1)


def tidy(I, count):
    out = np.zeros(len(I), np.uint32); mo.optimize_vertex_cache(out, I.astype(np.uint32), len(I), count); return out


def thin(job):
    path, part = job
    h, b = read(path); h = h['parts'][part]; f = open(path, 'rb')
    g = lambda k, t: (f.seek(b + h[k][0]), np.frombuffer(f.read(h[k][1]), t))[1]
    P, N, C, U, W = (g(k, '<f4').reshape(-1, w) for k, w in (('p', 3), ('n', 3), ('c', 4), ('uv', 2), ('uv2', 2))); I = g('i', '<i4').reshape(-1, 3)
    if part.startswith('cast'):                          # shape is all that matters: one point where several met, and no colour
        _, first, i = np.unique(np.round(P * 2e3), axis=0, return_index=True, return_inverse=True); P = P[first]; I = i.reshape(-1).astype('<i4')[I]
        I = I[(I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2]) & (I[:, 0] != I[:, 2])]; N, C, U, W = (np.broadcast_to(np.zeros(1, '<f4'), (len(P), q)).copy() for q in (3, 4, 2, 2)); N[:, 1] = 1
    small, far = '~' in part, part.startswith('shore'); true_ = .0015 if part.startswith(('lite', 'shore', 'walls', 'civic')) else .0005          # how far from the shape as built, at arm's length
    cell = 160. if far else 72. if part == 'ground' else 15. if not small else 20. if part.endswith('2') else 12.
    # what is all one thing and not too big stays in one block; where a wall or the ground must be cut, both sides hold on to the points of the cut, or light would show through
    spot = np.unique(np.round(P * 1e4).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1); S = spot[I]; n = S.max() + 1
    l = connected_components(coo_matrix((np.ones(len(S) * 2), (np.r_[S[:, 0], S[:, 1]], np.r_[S[:, 1], S[:, 2]])), (n, n)), directed=False)[1]; m = l.max() + 1; lo, hi = np.full((m, 3), 9e9), np.full((m, 3), -9e9); np.minimum.at(lo, l[spot], P); np.maximum.at(hi, l[spot], P); l = l[S[:, 0]]
    whole = np.ptp(np.stack([lo, hi]), 0)[:, [0, 2]].max(1)[l] < 9.; mid = np.where(whole[:, None], ((lo + hi) / 2)[l], P[I[:, 0]])
    t = np.floor(mid[:, [0, 2]] / cell).astype(int); _, own = np.unique(t, axis=0, return_inverse=True); own = own.reshape(-1); out = {}
    a, b_ = np.full(n, 1 << 30), np.full(n, -1); np.minimum.at(a, S.reshape(-1), np.repeat(own, 3)); np.maximum.at(b_, S.reshape(-1), np.repeat(own, 3)); cut = ((a < b_)[spot]).astype(np.uint8)
    seen = np.concatenate([N, np.sqrt(np.clip(C, 0, 4)), np.sqrt(np.clip(U, 0, 4)), W], 1).astype(np.float32)         # as the eye takes it
    for q in range(own.max() + 1):
        use, i = np.unique(I[own == q], return_inverse=True); i = i.reshape(-1).astype(np.uint32)
        p, a = np.ascontiguousarray(P[use]), np.ascontiguousarray(seen[use]); size = np.ptp(p, 0).max(); held = np.ascontiguousarray(cut[use])
        # how much of each may change: a mistake of `err` metres is as bad as this much turn, tint, light
        w = lambda err, turn, tint: err / size * np.array([1 / turn] * 3 + [1 / tint] * 6 + [4.] * 2)
        if part.startswith('cast'): i = fewer(i, p, a, w(1, 1, 1) * 0, .03, held=held)
        elif part not in ('ground', 'meadow'):               # a hair off a wall is nothing, but it's more than the thickness of a label on a tin
            fine = delicate(i, p, a[:, 9]); T = i.reshape(-1, 3); i = np.concatenate([fewer(T[k].reshape(-1).copy(), p, a, w(e, .05, .012), e, held=held) for k, e in ((fine == 0, true_), (fine == 1, min(true_, .0004)), (fine == 2, .00012)) if k.any()])
        lods, more = [], {}
        if len(i) > 900:
            last = len(i); kind = np.floor(a[i[::3], 9] + .5); rod = slender(i, p) if part != 'ground' and not far else kind < 0; body = (kind != WEED) & (kind != TILE); twig, roof, rods, rest = (i.reshape(-1, 3)[k].reshape(-1).copy() for k in (kind == WEED, kind == TILE, body & rod, body & ~rod)); r = leaves(twig, p) if len(twig) else None
            for e, part_ in list(zip(STEPS, LEAVES))[true_ > .001:3 if small else None]:
                j = fewer(rest, p, a, w(e, .2 + e * .5, .03 + e * .1) if e > .004 else w(e, .06, .015), e, part != 'ground', part == 'ground', held) if len(rest) else rest
                if len(j) and part not in ('ground', 'meadow') and not far: j = recorner(j, p, a, more)
                if len(rods): j = np.r_[j, fewer(rods, p, a, w(e * .3, .5, .12), e * .3, True, held=held)]          # a rope a pixel wide is still a rope: it stays three times as far
                if len(roof): j = np.r_[j, fewer(roof, p, a, w(min(e, .02), .3, .04), min(e, .02), held=held)]          # tiles get plainer but never go, or there'd be holes
                if len(twig): j = np.r_[j, twig.reshape(-1, 3)[r < part_].reshape(-1)]
                j = j.astype(np.uint32)
                if len(j) < last * .8 and len(j): lods.append((e * .96, j)); last = len(j)
        keep, _ = np.unique(i, return_inverse=True); new = np.zeros(len(use), np.int32); new[keep] = np.arange(len(keep)); src = lie = use[keep]; at = src
        if more: q_ = use[np.array(list(more))]; at, src, lie = np.r_[at, q_[:, 0]], np.r_[src, q_[:, 1]], np.r_[lie, q_[:, 2]]; new = np.r_[new, len(keep) + np.arange(len(q_), dtype=np.int32)]
        d = dict(p=P[at], n=N[lie], c=C[src], uv=U[src], uv2=W[src], i=tidy(new[i], len(at)).astype('<i4'))
        for n, (e, j) in enumerate(lods): d[f'l{n}'] = tidy(new[j], len(at)).astype('<i4')
        d['errs'] = [e for e, _ in lods]; out[f'{part}.{q}'] = d
    if 'col' in h: out[f'{part}.0']['col'] = g('col', '<f4')
    return part, len(I), out


if __name__ == '__main__':
    t = time.time(); path, to = sys.argv[1:3]; head, _ = read(path); parts = sorted(head['parts'], key=lambda k: -head['parts'][k]['i'][1])
    with Pool(4) as pool, open(to + '.raw', 'wb') as raw:
        done, at, was, now, far = {}, 0, 0, 0, 0
        for part, n, out in pool.imap_unordered(thin, [(path, p) for p in parts], chunksize=1):
            was += n
            for k, d in out.items():
                e = {'errs': d.pop('errs')}; now += len(d['i']) // 3
                for l, a in d.items(): b = np.ascontiguousarray(a).tobytes(); e[l] = [at, len(b)]; raw.write(b); at += len(b)
                done[k] = e
    j = json.dumps(dict(meta=head['meta'], parts=done)).encode()
    import os, shutil
    with open(to, 'wb') as f: f.write(struct.pack('<I', len(j))); f.write(j); shutil.copyfileobj(open(to + '.raw', 'rb'), f)
    os.remove(to + '.raw'); print('thinned %.1fs: %d triangles to %d, %d blocks' % (time.time() - t, was, now, len(done)))
