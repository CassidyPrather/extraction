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
LEAVES = [1, 1, 1, .85, .6, .42, .28, .15, .06]             # leaves can't be merged: a tree further off has fewer. But across the lake a tree is one lump, and all of them stay
CROWNS = [1, 1, .90, .74, .50, .20, .04, 0, 0]            # a tree's boughs are whole without them, and have leaves painted on
FLANKS = .06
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


def delicate(i, p, kind, tint):
    """Which triangles belong to something small, or finely made (1), and which to a detail on it (2)? Or is it a picture, large, flat and finely drawn (3)?"""
    T = i.reshape(-1, 3).astype(np.int64); q = np.unique(np.round(p * 1e4), axis=0, return_inverse=True)[1].reshape(-1)[T]; n = q.max() + 1
    _, l = connected_components(coo_matrix((np.ones(len(q) * 2), (np.r_[q[:, 0], q[:, 1]], np.r_[q[:, 1], q[:, 2]])), (n, n)), directed=False); l = l[q[:, 0]]; c = p[T]; m = l.max() + 1
    lo, hi = np.full((m, 3), 9e9), np.full((m, 3), -9e9); np.minimum.at(lo, l, c.min(1)); np.maximum.at(hi, l, c.max(1)); edge = np.bincount(l, np.linalg.norm(c - np.roll(c, 1, 1), axis=2).mean(1), m) / np.maximum(np.bincount(l, minlength=m), 1)
    k = np.floor(kind[T[:, 0]] + .5); far = np.linalg.norm(hi - lo, axis=1); f = (((far < .5) | (edge < .035)).astype(int) + ((far < .2) & (edge < .02)))[l] * ~np.isin(k, (WEED, TILE)); f[(k == 0) & ((far > .5) & (edge < .035) & (np.sort(hi - lo, 1)[:, 0] < .25))[l]] = 3; tl, th = np.full((m, 3), 9e9), np.full((m, 3), -9e9); np.minimum.at(tl, l, tint[T].min(1)); np.maximum.at(th, l, tint[T].max(1)); f[(k == 0) & ((far < .3) & (edge < .02) & ((th - tl).max(1) > .3))[l]] = 3; return f          # a label is a picture too


def printed(T, p, tint):
    """The corners where one colour stops and another starts. The simplifier sees no harm in moving those, both sides being as they were, and letters come out torn."""
    use = np.unique(T); q = np.unique(np.round(p[use] * 1e4), axis=0, return_inverse=True)[1].reshape(-1); lo, hi = np.full((q.max() + 1, 3), 9e9), np.full((q.max() + 1, 3), -9e9); np.minimum.at(lo, q, tint[use]); np.maximum.at(hi, q, tint[use])
    o = np.zeros(len(p), np.uint8); o[use] = (hi - lo).max(1)[q] > .08; return o


def bodies(i, p):
    """Which body each corner belongs to: what hangs together at the same points."""
    T = i.reshape(-1, 3).astype(np.int64); q = np.unique(np.round(p * 1e4).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1); S = q[T]; n = q.max() + 1
    return connected_components(coo_matrix((np.ones(len(S) * 2), (np.r_[S[:, 0], S[:, 1]], np.r_[S[:, 1], S[:, 2]])), (n, n)), directed=False)[1][q]


def skin(j, p, l, m):
    T = j.reshape(-1, 3); return np.bincount(l[T[:, 0]], np.linalg.norm(np.cross(p[T[:, 1]] - p[T[:, 0]], p[T[:, 2]] - p[T[:, 0]]), axis=1), m)


def mended(j, was, p, l, first, long, e, small=2.5, left=.66):
    """A plainer body that has lost a third of its skin is not plainer, it is a ruin: a post become wires, a shutter without slats. It stays as it was one step nearer."""
    bad = (skin(j, p, l, len(first)) < first * left) & (long > e * small)
    return np.r_[j.reshape(-1, 3)[~bad[l[j[::3]]]], was.reshape(-1, 3)[bad[l[was[::3]]]]].reshape(-1).astype(np.uint32)


def slender(i, p):
    """Which triangles belong to something as thin as a rope: from inside it the way out is near, both straight through and to one side."""
    T = i.reshape(-1, 3); c = p[T]; n = np.cross(c[:, 2] - c[:, 0], c[:, 1] - c[:, 0]); L = np.linalg.norm(n, axis=1, keepdims=True); n = n / np.maximum(L, 1e-12); g = c.mean(1)
    s = EmbreeScene(); TriangleMesh(s, c.astype(np.float32)); go = lambda o, d: s.run(o.astype(np.float32), d.astype(np.float32), query='DISTANCE')
    a = go(g - n * 4e-4, -n); mid = g - n * (np.minimum(a, .2) / 2)[:, None]; best = np.full(len(T), 9.)
    u = np.cross(n, np.where(np.abs(n[:, 1:2]) < .8, [[0., 1, 0]], [[1., 0, 0]])); u /= np.maximum(np.linalg.norm(u, axis=1, keepdims=True), 1e-9); v = np.cross(n, u)
    for k in range(6): d = u * math.cos(k * math.pi / 6) + v * math.sin(k * math.pi / 6); best = np.minimum(best, go(mid, d) + go(mid, -d))
    thin_ = (a < .10) & (best < .13); l = bodies(i, p)[T[:, 0]]; big = L[:, 0]          # all of a body or none of it: a post of which half the faces went another way came apart
    return (np.bincount(l, big * thin_) / np.maximum(np.bincount(l, big), 1e-12))[l] > .35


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


BARY = np.array([(a, b, 6 - a - b) for a in range(7) for b in range(7 - a)], float) / 6 * .88 + .04; FIT = np.linalg.pinv(BARY)


def true_colours(lists, p, a, P0, T0, A0):
    """A simplified triangle hangs on whatever corners were left, and one left in a dark joint would darken the whole stone.
    So look at the real surface under each triangle, and give its corners the colour and light that fit it best. Only colour can call for it, and over a good part of the triangle: a rail that covers its foot is no reason. Light changes gently, and is right already.
    lists: (triangles, how far off they may be). Returns them over p and a with the new corners added."""
    s = EmbreeScene(); TriangleMesh(s, P0[T0].astype(np.float32)); f0 = np.cross(P0[T0[:, 2]] - P0[T0[:, 0]], P0[T0[:, 1]] - P0[T0[:, 0]]); f0 /= np.linalg.norm(f0, axis=1, keepdims=True) + 1e-12; k0 = np.floor(A0[T0[:, 0], 9] + .5); out, P_, A_, count = [], [p], [a], len(p)
    for I, e in lists:
        T = I.reshape(-1, 3).astype(np.int64).copy(); out.append(T); f = np.cross(p[T[:, 2]] - p[T[:, 0]], p[T[:, 1]] - p[T[:, 0]]); L = np.linalg.norm(f, axis=1); kind = np.floor(a[T[:, 0], 9] + .5); big = np.flatnonzero((L > 4e-4) & np.isin(kind, (2, 3, 5, 10, 12, 14))); hung = []          # what is laid in pieces with joints: stone, boards, ground. On anything else colours would run, or be another layer's
        for w in np.array_split(big, len(big) // 40000 + 1):
            if not len(w): continue
            n = f[w] / L[w, None]; c = p[T[w]]; x = np.einsum('qk,tkj->tqj', BARY, c); have = a[T[w], 3:9]; now = np.einsum('qk,tkj->tqj', BARY, have); d = np.repeat(-n, len(BARY), 0); h = .0025 + e; o = x.reshape(-1, 3) - d * h
            hit = s.run(o.astype(np.float32), d.astype(np.float32), output=1); j = hit['primID']; ok = (j >= 0) & (hit['tfar'] < 2 * h); j = np.where(ok, j, 0); ok &= ((f0[j] * -d).sum(1) > .8) & (k0[j] == np.repeat(kind[w], len(BARY)))
            u, v = hit['u'][:, None], hit['v'][:, None]; real = A0[T0[j, 0], 3:9] * (1 - u - v) + A0[T0[j, 1], 3:9] * u + A0[T0[j, 2], 3:9] * v; ok = ok.reshape(len(w), -1); real = np.where(ok[..., None], real.reshape(now.shape), now)
            fit = np.clip(np.einsum('kq,tqj->tkj', FIT, real), real.min(1)[:, None], real.max(1)[:, None]); off = (np.abs(fit - have)[..., :3].max(2) > .06) & (ok.sum(1) > len(BARY) * .6)[:, None] & ((np.abs(real - now)[..., :3].max(2) > .06).mean(1) > .35)[:, None]; i_, k_ = np.nonzero(off)
            hung.append((w[i_], k_, fit[i_, k_]))
        if not hung or not sum(len(q[0]) for q in hung): continue
        i_, k_, c = (np.concatenate(q) for q in zip(*hung)); v = T[i_, k_]; g = c[:, :3].mean(1) + c[:, 4:].sum(1) * .5; low = np.full(len(p), 9.); np.minimum.at(low, v, g)          # corners at one point that agree share one, so a stone's face stays smooth
        _, first, inv = np.unique(np.stack([v, np.floor((g - low[v]) / .14).astype(np.int64)], 1), axis=0, return_index=True, return_inverse=True); inv = inv.reshape(-1); m = np.bincount(inv)
        new = a[v[first]].copy(); new[:, 3:9] = np.stack([np.bincount(inv, c[:, q]) / m for q in range(6)], 1); T[i_, k_] = count + inv; count += len(first); P_.append(p[v[first]]); A_.append(new.astype(np.float32))
    return out, np.concatenate(P_), np.concatenate(A_)


def tidy(I, count):
    out = np.zeros(len(I), np.uint32); mo.optimize_vertex_cache(out, I.astype(np.uint32), len(I), count); return out


def plain(d, err):
    """The bare shape of a block, a centimetre or so off, without weed or tiles: what the lantern's shadows are made from."""
    p, i = d['p'], d['i'].reshape(-1, 3); k = np.floor(d['uv2'][i[:, 0], 0] + .5); i, k = i[(k != WEED) & (k != TILE)], k[(k != WEED) & (k != TILE)]; out = [np.zeros((0, 3, 3), np.float32)]
    side = np.round(d['n']) * (np.floor(d['uv2'][:, :1] + .5) == 11)          # 11 is cloth: its front and back lie on each other, and taken for one body it would shrink from its edges to nothing
    _, first, inv = np.unique(np.c_[np.round(p * 1e3), side], axis=0, return_index=True, return_inverse=True); p = np.ascontiguousarray(p[first], np.float32); i = inv.reshape(-1)[i]; whole = (i[:, 0] != i[:, 1]) & (i[:, 1] != i[:, 2]) & (i[:, 0] != i[:, 2])
    for w, e in (whole & (k != 11), err), (whole & (k == 11), min(err, .006)):
        if w.any(): out.append(p[fewer(i[w].reshape(-1).astype(np.uint32), p, np.zeros((len(p), 1), np.float32), np.zeros(1), e, True)].reshape(-1, 3, 3))
    return np.concatenate(out)


def thin(job):
    path, part = job
    h, b = read(path); h = h['parts'][part]; f = open(path, 'rb')
    g = lambda k, t: (f.seek(b + h[k][0]), np.frombuffer(f.read(h[k][1]), t))[1]
    P, N, C, U, W = (g(k, '<f4').reshape(-1, w) for k, w in (('p', 3), ('n', 3), ('c', 4), ('uv', 2), ('uv2', 2))); I = g('i', '<i4').reshape(-1, 3)
    if part.startswith('cast'):                          # shape is all that matters: one point where several met, and no colour
        _, first, i = np.unique(np.round(P * 2e3), axis=0, return_index=True, return_inverse=True); P = P[first]; I = i.reshape(-1).astype('<i4')[I]
        I = I[(I[:, 0] != I[:, 1]) & (I[:, 1] != I[:, 2]) & (I[:, 0] != I[:, 2])]; N, C, U, W = (np.broadcast_to(np.zeros(1, '<f4'), (len(P), q)).copy() for q in (3, 4, 2, 2)); N[:, 1] = 1
    small, far = '~' in part, part.startswith('shore'); true_ = .014 if part.startswith('lite') else .0015 if part.startswith(('shore', 'walls', 'civic')) else .0005          # how far from the shape as built, at arm's length
    cell = 160. if far else 72. if part == 'ground' else 15. if not small else 20. if part.endswith('2') else 12.
    # what is all one thing and not too big stays in one block; where a wall or the ground must be cut, both sides hold on to the points of the cut, or light would show through
    spot = np.unique(np.round(P * 1e4).astype(np.int64), axis=0, return_inverse=True)[1].reshape(-1); S = spot[I]; n = S.max() + 1
    l = connected_components(coo_matrix((np.ones(len(S) * 2), (np.r_[S[:, 0], S[:, 1]], np.r_[S[:, 1], S[:, 2]])), (n, n)), directed=False)[1]; m = l.max() + 1; lo, hi = np.full((m, 3), 9e9), np.full((m, 3), -9e9); np.minimum.at(lo, l[spot], P); np.maximum.at(hi, l[spot], P); l = l[S[:, 0]]
    whole = np.ptp(np.stack([lo, hi]), 0)[:, [0, 2]].max(1)[l] < 9.; mid = np.where(whole[:, None], ((lo + hi) / 2)[l], P[I[:, 0]])
    t = np.floor(mid[:, [0, 2]] / cell).astype(int)
    if far: near = (mid[:, 2] < 0) | (np.abs(mid[:, 0]) < 108) & (mid[:, 2] < 130); t[near] = np.floor(mid[near][:, [0, 2]] / 54.).astype(int) + 1000          # the home shore and the nearest fields in smaller blocks: you stand on them, and only half is ever in front of you
    _, own = np.unique(t, axis=0, return_inverse=True); own = own.reshape(-1); out = {}
    a, b_ = np.full(n, 1 << 30), np.full(n, -1); np.minimum.at(a, S.reshape(-1), np.repeat(own, 3)); np.maximum.at(b_, S.reshape(-1), np.repeat(own, 3)); cut = ((a < b_)[spot]).astype(np.uint8)
    seen = np.concatenate([N, np.sqrt(np.clip(C, 0, 4)), np.sqrt(np.clip(U, 0, 4)), W], 1).astype(np.float32)         # as the eye takes it
    for q in range(own.max() + 1):
        use, i = np.unique(I[own == q], return_inverse=True); i = i.reshape(-1).astype(np.uint32)
        p, a = np.ascontiguousarray(P[use]), np.ascontiguousarray(seen[use]); size = np.ptp(p, 0).max(); held = np.ascontiguousarray(cut[use]); drawn = np.zeros(0, np.uint32)
        # how much of each may change: a mistake of `err` metres is as bad as this much turn, tint, light
        w = lambda err, turn, tint: err / size * np.array([1 / turn] * 3 + [1 / tint] * 6 + [4.] * 2)
        if part.startswith('cast'):          # a leg or a rail three centimetres out is gone, shadow and all
            r_ = np.repeat(slender(i, p), 3); i = np.concatenate([fewer(i[k_], p, a, w(1, 1, 1) * 0, e_, held=held) for k_, e_ in ((~r_, .03), (r_, .012)) if k_.any()])
        elif part not in ('ground', 'meadow'):               # a hair off a wall is nothing, but it's more than the thickness of a label on a tin
            fine = delicate(i, p, a[:, 9], a[:, 3:6]); T = i.reshape(-1, 3); i = np.concatenate([fewer(T[k].reshape(-1).copy(), p, a, w(e, .05, .012), e, held=held) for k, e in ((fine == 0, true_), (fine == 1, min(true_, .0004)), (fine == 2, .00012)) if k.any()])
            if (fine == 3).any(): firm = held | printed(T[fine == 3], p, a[:, 3:6]); drawn = fewer(T[fine == 3].reshape(-1).copy(), p, a, w(.0004, .05, .0003), .0004, held=firm)
        CAP = .16 if far else .024; lods, more = [], {}; ink = drawn; i = np.r_[i, drawn]
        if len(i) > 900:
            last = len(i); i_ = i; i = i[:len(i) - len(drawn)]; kind = np.floor(a[i[::3], 9] + .5); rod = slender(i, p) if part != 'ground' and not far else kind == 14; over = far and p[:, 2].mean() > 150; crown = (kind == WEED) & (a[i[::3], 9] % 1 > .2); flank = far & (kind == 2) & (a[i[::3], 9] % 1 > .05) & (a[i[::3], 9] % 1 < .2); body = ((kind != WEED) | over | crown) & (kind != TILE); part_g = a[i[::3], 9] % 1; sprig = (kind == WEED) & (part_g > .02) & (part_g < .07); near_ = i.reshape(-1, 3)[sprig].reshape(-1)          # a spray of leaves: seven of them near by, one blade that size from further off (trees.py)
            glass = (kind == WEED) & (a[i[::3], 10] == 0) & part.startswith(('civic', 'lite')); panes = i.reshape(-1, 3)[glass].reshape(-1)          # stained: painted as leaves are, but it doesn't thin out
            twig, roof, rods, rest = (i.reshape(-1, 3)[k].reshape(-1).copy() for k in ((kind == WEED) & (not over) & ~crown & ~sprig & ~glass, kind == TILE, body & rod, body & ~rod & ~crown & ~flank)); r = leaves(twig, p) if len(twig) else None; skins, sides = (i.reshape(-1, 3)[k].reshape(-1).copy() for k in (crown & ~rod, flank & ~rod))
            small_ = 7 if part.startswith('cast') else 1.3 if part.startswith('lite') else 2.5; left = .85 if part.startswith('lite') else .66; whole_ = part not in ('ground', 'meadow') and not far; was_ = [rest, rods]
            if whole_: lab = bodies(i, p); m = lab.max() + 1; first = [skin(k, p, lab, m) for k in was_]; lo_, hi_ = np.full((m, 3), 9e9), np.full((m, 3), -9e9); np.minimum.at(lo_, lab, p); np.maximum.at(hi_, lab, p); long = np.linalg.norm(hi_ - lo_, axis=1); slat = (np.bincount(lab[i[::3]], minlength=m) <= 4) & (np.bincount(lab[i[::3]], kind == 13, m) > 0) & (long > .12); long[slat] = np.maximum(long[slat], 1.3)          # a slat goes when its shutter goes, or the shutter is an empty frame
            for e, part_ in list(zip(STEPS, CROWNS if far else LEAVES))[true_ > .001:3 if small else 4 if part.startswith('cast') else None]:          # what stops the sun may not be a hand out, or it comes in at the corners of rooms
                j = fewer(rest, p, a, w(e, .2 + e * .5, .03 + e * .1) if e > .004 else w(e, .06, .015), e, part != 'ground', part == 'ground', held) if len(rest) else rest
                if len(rest) and whole_: j = was_[0] = mended(j, was_[0], p, lab, first[0], long, e, small_, left)
                if len(j) and part not in ('ground', 'meadow') and not far: j = recorner(j, p, a, more)
                if len(ink): ink = fewer(ink, p, a, w(e, .2 + e * .5, e * .25), e, held=firm if e < .003 else held); j = np.r_[j, ink]
                if len(rods): thin_ = e * (.8 if part.startswith('cast') else .3); k_ = fewer(rods, p, a, w(thin_, .5, .12), thin_, True, held=held); k_ = was_[1] = mended(k_, was_[1], p, lab, first[1], long, e, small_, left) if whole_ else k_; j = np.r_[j, k_]          # a rope a pixel wide is still a rope: it stays three times as far
                if len(roof): j = np.r_[j, fewer(roof, p, a, w(min(e * .6, CAP), .3, .04), min(e * .6, CAP), held=held)]          # tiles get plainer, half as fast as the rest, being all edges, but never go, or there'd be holes
                if len(skins): e_ = min(e * .7, .3); j = np.r_[j, fewer(skins, p, a, w(e_, 1.2, 1.2), e_, True, held=held)]          # boughs are lumps of leaves, and nobody knows their right shape: but past a foot or so they tear, and a crown is an umbrella blown inside out
                if len(sides) and e < FLANKS: j = np.r_[j, fewer(sides, p, a, w(e, .2 + e * .5, .03 + e * .1), e, True, held=held)]          # the sides of the stones in a field wall: five centimetres at most, and then only the fronts are left
                if len(twig): g_ = a[twig[::3], 9] % 1; j = np.r_[j, twig.reshape(-1, 3)[(r < part_) & ((e > .04) | (g_ < .07) | (g_ > .13))].reshape(-1), near_ if e < .04 else near_[:0]]
                j = np.r_[j, panes].astype(np.uint32)
                if len(j) < last * (.95 if part.startswith('cast') else .8) and len(j): lods.append((e * .96, j)); last = len(j)
            i = i_
        i = i.reshape(-1, 3)[(np.abs(a[i[::3], 9] - 6.10) > .03)].reshape(-1)
        q_ = np.array(list(more), int).reshape(-1, 3); pp, aa = p[np.r_[np.arange(len(p)), q_[:, 0]]], np.r_[a, np.c_[a[q_[:, 2], :3], a[q_[:, 1], 3:]].astype(np.float32)]; every = [i] + [j for _, j in lods]
        if part not in ('ground', 'meadow') and not far and not part.startswith(('cast', 'lite')): every, pp, aa = true_colours([(j, e) for j, e in zip(every, [true_] + [e for e, _ in lods])], pp, aa, p, np.unique(I[own == q], return_inverse=True)[1].reshape(-1, 3), a)
        keep, new = np.unique(np.concatenate([np.asarray(j).reshape(-1) for j in every]), return_inverse=True); every = np.split(new.reshape(-1).astype(np.uint32), np.cumsum([np.size(j) for j in every])[:-1]); pp, aa = pp[keep], aa[keep]
        d = dict(p=pp, n=aa[:, :3], c=aa[:, 3:7] ** 2, uv=aa[:, 7:9] ** 2, uv2=aa[:, 9:11], i=tidy(every[0], len(pp)).astype('<i4'))
        for n, j in enumerate(every[1:]): d[f'l{n}'] = tidy(j, len(pp)).astype('<i4')
        d['errs'] = [e for e, _ in lods]; out[f'{part}.{q}'] = d
    if 'col' in h: out[f'{part}.0']['col'] = g('col', '<f4')
    return part, len(I), out, [plain(d, .006 if small else .016) for d in out.values()] if not far and not part.startswith(('cast', 'lite', 'ground', 'meadow')) else []


if __name__ == '__main__':
    t = time.time(); path, to = sys.argv[1:3]; head, _ = read(path); parts = sorted(head['parts'], key=lambda k: -head['parts'][k]['i'][1])
    with Pool(4) as pool, open(to + '.raw', 'wb') as raw:
        done, at, was, now, far, bare = {}, 0, 0, 0, 0, []
        for part, n, out, shapes in pool.imap_unordered(thin, [(path, p) for p in parts], chunksize=1):
            was += n; bare += shapes
            for k, d in out.items():
                e = {'errs': d.pop('errs')}; now += len(d['i']) // 3
                for l, a in d.items(): b = np.ascontiguousarray(a).tobytes(); e[l] = [at, len(b)]; raw.write(b); at += len(b)
                done[k] = e
        T = np.concatenate(bare); _, own = np.unique(np.floor(T.mean(1)[:, [0, 2]] / 6).astype(int), axis=0, return_inverse=True); own = own.reshape(-1); o = np.argsort(own, kind='stable'); T, own = T[o], own[o]          # small blocks, for a light that reaches nine metres
        for q, x in enumerate(np.split(T, np.flatnonzero(np.diff(own)) + 1)):
            p, i = np.unique(x.reshape(-1, 3), axis=0, return_inverse=True); done[f'shade.{q}'] = e = {}
            for l, a in dict(p=p.astype('<f4'), i=i.reshape(-1).astype('<i4')).items(): b = a.tobytes(); e[l] = [at, len(b)]; raw.write(b); at += len(b)
        print('lantern: %d triangles in %d blocks' % (len(T), own[-1] + 1))
    j = json.dumps(dict(meta=head['meta'], parts=done)).encode()
    import os, shutil
    with open(to, 'wb') as f: f.write(struct.pack('<I', len(j))); f.write(j); shutil.copyfileobj(open(to + '.raw', 'rb'), f)
    os.remove(to + '.raw'); print('thinned %.1fs: %d triangles to %d, %d blocks' % (time.time() - t, was, now, len(done)))
