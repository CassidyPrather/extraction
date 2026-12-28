"""What stands on tables, shelves, desks and sills darkens the wood round its foot. The light kept in a table's four corners knows nothing of a mug.
cd tools && python3 sits.py        after a build of the town -> build/sits.png (how much is taken, to the centimetre) and build/sits.json (where each piece of it lies)"""
import json, pickle, math, sys, numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import connected_components
from scipy.ndimage import gaussian_filter
from stands import scene, UP
from town import HALLS, CHUNKS, WEED
S, R, RAYS, W = .01, .11, 48, 2048

def surfaces(s, n, x0, z0, nx, nz, top, low):
    """Every level place in a box of the world that has air over it, a square centimetre at a time: column, height, lie."""
    i, k = (a.ravel() for a in np.meshgrid(np.arange(nx), np.arange(nz))); y = np.full(len(i), top); out = []
    for _ in range(40):
        o = np.stack([x0 + (i + .5) * S, y, z0 + (k + .5) * S], 1).astype('f4'); r = s.run(o, np.broadcast_to(-UP, o.shape).astype('f4').copy(), output=1); ok = r['primID'] >= 0; h = o[:, 1] - r['tfar']; ok &= h > low
        i, k, h, p = i[ok], k[ok], h[ok], r['primID'][ok]
        if not len(i): break
        up = n[p, 1] > .93; out.append((i[up], k[up], h[up], p[up])); y = h - 1.5e-3
    i, k, h, p = (np.concatenate(a) for a in zip(*out)); o = np.stack([x0 + (i + .5) * S, h + 1e-3, z0 + (k + .5) * S], 1).astype('f4'); r = s.run(o, np.broadcast_to(UP, o.shape).astype('f4').copy(), output=1)
    free = (r['primID'] < 0) | (r['tfar'] > .012) & (n[r['primID'], 1] < 0); return i[free], k[free], h[free]          # inside a thing the first face over you is seen from behind

def sheets(i, k, h, nx):
    """Neighbours at one height belong together."""
    o = np.lexsort((h, i * 1000003 + k)); i, k, h = i[o], k[o], h[o]; key = (i.astype(np.int64) * 100000 + k) * 100000 + np.round((h + 40) * 1000).astype(np.int64); a_, b_ = [], []          # a millimetre is one step of the key
    for di, dk in ((1, 0), (0, 1)):
        want = ((i + di).astype(np.int64) * 100000 + k + dk) * 100000 + np.round((h + 40) * 1000).astype(np.int64); at = np.searchsorted(key, want - 4); hit = at < len(key); hit[hit] &= key[at[hit]] <= want[hit] + 4; a_.append(np.flatnonzero(hit)); b_.append(at[hit])
    a_, b_ = np.concatenate(a_), np.concatenate(b_); return i, k, h, connected_components(coo_matrix((np.ones(len(a_)), (a_, b_)), (len(i), len(i))), False)[1]

def taken(s, P, n):
    """How much of what is over each point stands within reach of a finger."""
    q = (np.arange(RAYS) + .5) / RAYS; r, a = np.sqrt(q), np.arange(RAYS) * 2.399963; g = np.random.default_rng(1).uniform(0, 6.283, len(P)); u = np.cross(n, [0, 0, 1.]); u /= np.linalg.norm(u); v = np.cross(n, u); out = np.zeros(len(P))
    for r_, a_, c in zip(r, a, np.sqrt(1 - q)):
        d = np.outer(r_ * np.cos(a_ + g), u) + np.outer(r_ * np.sin(a_ + g), v) + c * n; f = s.run((P + n * .0025).astype('f4'), d.astype('f4'), output=1); t = np.where(f['primID'] >= 0, f['tfar'], 9.); out += np.clip(1 - t / R, 0, 1)
    return out / RAYS

if __name__ == '__main__':
    T = []; tables = []
    for c in CHUNKS:
        if c in ('meadow', 'shore'): continue
        m = pickle.load(open(f'../build/cache/{c}.mesh', 'rb'))[1]; n = len(T); T += [np.asarray(p, 'f4') for p, k in zip(m.P, m.K) if len(p) and k[0] != WEED]
        for t, a, b in m.tags:
            if t in ('stall', 'cart', 'treebench', 'bench', 'well', 'crate') and c == 'props': q = np.concatenate([p.reshape(-1, 3) for p in m.P[a:b]]); tables.append((q.min(0), q.max(0)))
    T = np.concatenate(T); fl = np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]); n = fl / np.maximum(np.linalg.norm(fl, axis=1, keepdims=True), 1e-12); mid = T.mean(1); s = None
    base = dict(zip([(36.5, -3.6), (-20.6, -52), (-18.8, 31.2), (2.4, 31.2), (31, 43.4), (1.2, -17.6), (-9.6, -17.2)], [(-17.5, 2), (-10.5, 2), (-21.5, 2), (-21.5, 2), (-25., 2), (-17.5, 1), (.11, 1)]))          # the ground floor of each, and how many you can stand on
    rooms = [(x - u + .3, z - v + .3, x + u - .3, z + v - .3, [(base[x, z][0] + 2.9 * f + .15, base[x, z][0] + 2.9 * f + 2.1) for f in range(base[x, z][1])]) for x, z, u, v in HALLS] + [(-4.6, -96.6, 4.6, -87.6, [(1.28, 3.3)])] + [(a[0] - .1, a[2] - .1, b[0] + .1, b[2] + .1, [(a[1] + .15, b[1] + .01)]) for a, b in tables]
    out, pieces, total = [], [], 0
    for j, (x0, z0, x1, z1, reach) in enumerate(rooms):
        near = (T[..., 0].max(1) > x0 - .3) & (T[..., 0].min(1) < x1 + .3) & (T[..., 2].max(1) > z0 - .3) & (T[..., 2].min(1) < z1 + .3); s = scene(T[near]); own = n[near]; nx, nz = int((x1 - x0) / S), int((z1 - z0) / S)
        i, k, h = (np.concatenate(a) for a in zip(*[surfaces(s, own, x0, z0, nx, nz, b_, a_) for a_, b_ in reach])); i, k, h, lab = sheets(i, k, h, nx); size = np.bincount(lab); quads = []
        for l in np.flatnonzero((size > 350) & (size < 32000)):          # bigger is a floor, and that is touch.py's
            w = np.flatnonzero(lab == l); a, b = i[w], k[w]; x, z = x0 + (a + .5) * S, z0 + (b + .5) * S; A = np.stack([np.ones(len(w)), x - x.mean(), z - z.mean()], 1); fit = np.linalg.lstsq(A, h[w], rcond=None)[0]; e = h[w] - A @ fit
            if np.quantile(np.abs(e), .95) > .004: continue
            up = np.array([-fit[1], 1, -fit[2]]); up /= np.linalg.norm(up); t = taken(s, np.stack([x, h[w], z], 1), up)
            if (t > .12).sum() < 6 or np.median(t) > .28: continue          # nothing on it, or shut in where nobody sees it
            a0, b0 = a.min() - 1, b.min() - 1; w_, h_ = a.max() - a0 + 2, b.max() - b0 + 2
            if len(w) < .3 * w_ * h_: continue
            g = np.zeros((h_, w_)); on = g.copy(); g[b - b0, a - a0] = t; on[b - b0, a - a0] = 1; g = gaussian_filter(g, .8) / np.maximum(gaussian_filter(on, .8), .2) * on
            total += len(w); lift = float(np.quantile(e, .99)) + .0009; X0, Z0 = x0 + a0 * S, z0 + b0 * S
            quads.append([[round(float(q), 4) for q in (X, fit[0] + fit[1] * (X - x.mean()) + fit[2] * (Z - z.mean()) + lift, Z)] + [c, d] for c, d in ((0, 0), (1, 0), (1, 1), (0, 1)) for X, Z in ((X0 + c * w_ * S, Z0 + d * h_ * S),)]); pieces.append((g, quads[-1]))
        print('room %d: %d surfaces, %d with something on them' % (j, (size > 350).sum(), len(quads)), flush=True)
        if quads: out.append(quads)
    img = np.zeros((4096, W), 'u1'); x = y = 1; row = 0
    for g, q in sorted(pieces, key=lambda p: -p[0].shape[0]):
        h_, w_ = g.shape
        if x + w_ + 1 > W: x, y, row = 1, y + row + 1, 0
        if y + h_ > len(img): sys.exit('no more room on the sheet')
        img[y:y + h_, x:x + w_] = np.round(np.clip(g, 0, 1) * 255); row = max(row, h_)
        for c in q: c[3], c[4] = (x + c[3] * w_) / W, y + c[4] * h_
        x += w_ + 1
    H = 1 << math.ceil(math.log2(y + row + 1)); from PIL import Image
    for g, q in pieces:
        for c in q: c[4] /= H
    Image.fromarray(img[:H], 'L').save('../build/sits.png'); json.dump(out, open('../build/sits.json', 'w')); print('sheet', W, H, 'square metres %.1f' % (total * S * S), len(pieces), 'pieces')
