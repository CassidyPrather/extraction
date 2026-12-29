"""Where things touch the street: how much of the sky just above every 5 cm of ground or floor is taken by what stands there.
The light kept in the corners of paving stones is too far apart to show a boot, or the foot of a chair, and without that they float.
python3 touch.py (from tools/, after a build of the town) -> build/touch.png: r is the light left, b and a how high the ground is, so a table top doesn't get what is under the table;
g is where it lies level enough for water to stand, as paint() has it, so nothing is mirrored on a swell beside a pool.   python3 touch.py level: only that"""
import json, pickle, os, sys, numpy as np
from multiprocessing import Pool
from scipy.ndimage import gaussian_filter, maximum_filter, minimum_filter, distance_transform_edt
from stands import scene, UP
from town import CHUNKS, WEED
S, X0, Z0, W, H = .05, -62., -98., 2480, 3240; R = .45; LOW = -30.          # as in touch() in paint.gdshaderinc
RAYS = 32
LOFTS = [(36.5, -3.6, -17.5), (-20.6, -52., -10.5), (-18.8, 31.2, -21.5), (2.4, 31.2, -21.5), (31., 43.4, -25.), (19.5, 3.6, -19.2)]; SLOT = [(20, -90), (30, -90), (40, -90), (50, -90), (40, -80), (50, -80)]          # floors above floors are kept where the map has only shore: 10 m squares round SLOT. The last is the bandstand's

def load(n):
    m = pickle.load(open(f'../build/cache/{n}.mesh', 'rb'))[1]; own = {i for t, a, b in m.tags if not t.startswith(('house', 'shades', 'stairs')) for i in range(a, b)}; b = [(np.asarray(P, 'f4'), i in own) for i, (P, K) in enumerate(zip(m.P, m.K)) if len(P) and K[0] != WEED]; q = np.concatenate([p for p, _ in b]); t = np.concatenate([np.full(len(p), o) for p, o in b])
    ok = (q[..., 0].max(1) > X0 - 1) & (q[..., 0].min(1) < X0 + W * S + 1) & (q[..., 2].max(1) > Z0 - 1) & (q[..., 2].min(1) < Z0 + H * S + 1); return q[ok], t[ok]
def down(s, x, z, y):                                         # what a drop would fall on, from there
    o = np.stack([x, y, z], -1).reshape(-1, 3).astype('f4'); r = s.run(o, np.broadcast_to(-UP, o.shape).astype('f4').copy(), output=1); return np.where(r['primID'] >= 0, o[:, 1] - r['tfar'], np.nan).reshape(x.shape), r['primID'].reshape(x.shape)
def level(x, z):
    P, N, K = [], [], []
    for n in CHUNKS:                                          # the ground, and what lies so low on it that a pool would be drawn over it: a kerb, a slate, a plank
        if n == 'meadow': continue
        m = pickle.load(open(f'../build/cache/{n}.mesh', 'rb'))[1]
        for p, q, k in zip(m.P, m.N, m.K):
            if len(p) == 0 or k[0] == WEED: continue
            p, q = np.asarray(p, 'f4'), np.asarray(q, 'f4'); zz = p[..., 2].mean(1); lv = np.select([zz < -36.5, zz < 16.6, zz < 35.6], [-10.5, -17.5, -21.5], -25.); ok = np.ones(len(p), bool) if n == 'ground' else (p[..., 1].max(1) < lv + .09) & (p[..., 1].min(1) > lv - .3)
            P.append(p[ok]); N.append(q[ok]); K.append(np.full(ok.sum(), k[0]))
    P, N, K = map(np.concatenate, (P, N, K)); s = scene(P); out = np.zeros(x.shape, 'f4')
    for c in range(0, len(x), 200):
        o = np.stack([x[c:c + 200], np.full_like(x[c:c + 200], 20.), z[c:c + 200]], -1).reshape(-1, 3).astype('f4'); r = s.run(o, np.broadcast_to(-UP, o.shape).astype('f4').copy(), output=1); i, u, v = r['primID'], r['u'][:, None], r['v'][:, None]
        n = N[i, 0] * (1 - u - v) + N[i, 1] * u + N[i, 2] * v; n = n[:, 1] / np.maximum(np.linalg.norm(n, axis=1), 1e-6); a = np.where(K[i] == 5, .995, .997); t = np.clip((n - a) / (.9993 - a), 0, 1)
        out[c:c + 200] = np.where((i >= 0) & np.isin(K[i], (5, 10)), t * t * (3 - 2 * t), 0).reshape(-1, x.shape[1])
    return np.clip(gaussian_filter(out, .8) * 1.5 - .5, 0, 1)          # to nothing by the edge of what stands clear
def part(rows):
    j, i = np.nonzero(NEAR[rows]); j = j + rows.start; n = len(i); out = np.ones(n, 'f4'); g = np.random.default_rng(rows.start)
    k = (np.arange(RAYS) + .5) / RAYS; r_ = np.sqrt(k); a = np.arange(RAYS) * 2.399963
    for c in range(0, n, 40000):
        jj, ii = j[c:c + 40000], i[c:c + 40000]; t = a[None] + g.uniform(0, 6.283, (len(ii), 1)); d = np.stack([r_ * np.cos(t), np.broadcast_to(np.sqrt(1 - k), t.shape), r_ * np.sin(t)], -1).astype('f4')
        o = np.stack([x[jj, ii], HIGH[jj, ii] + .012, z[jj, ii]], -1).astype('f4'); o = np.repeat(o, RAYS, 0); f = ALL.run(o, d.reshape(-1, 3), output=1)
        t = np.where(f['primID'] >= 0, f['tfar'], 9.).reshape(-1, RAYS); out[c:c + 40000] = (1 - np.clip(1 - t / R, 0, 1).mean(1)) * (1 - np.clip(1.3 - t / .13, 0, 1).mean(1))          # the second is for what lies flat
    return j, i, out

if __name__ == '__main__':
    from PIL import Image
    x, z = np.meshgrid(X0 + (np.arange(W) + .5) * S, Z0 + (np.arange(H) + .5) * S); FLAT = (level(x, z) * 255).round().astype(int); print('level %.2f' % (FLAT / 255).mean())
    if sys.argv[1:] == ['level']: a = np.array(Image.open('../build/touch.png')); a[..., 1] = FLAT; Image.fromarray(a, 'RGBA').save('../build/touch.png'); sys.exit()
    ground = scene(load('ground')[0]); base = np.full(x.shape, np.nan)
    for c in range(0, H, 200): base[c:c + 200] = down(ground, x[c:c + 200], z[c:c + 200], np.full_like(x[c:c + 200], 20.))[0]
    base = np.nan_to_num(base, nan=LOW); start = base + .30; start[(np.abs(x) < 5.5) & (z > -96.2) & (z < -62)] = np.maximum(start, 1.45)[(np.abs(x) < 5.5) & (z > -96.2) & (z < -62)]          # home and its jetty stand clear of the shore
    y_ = base * 0 + 99.; patch = []
    for i, (cx, cz, lv) in enumerate(LOFTS):
        u, v = SLOT[i]; j0, i0 = round((v - 5 - Z0) / S), round((u - 5 - X0) / S); w = (slice(j0, j0 + round(10 / S)), slice(i0, i0 + round(10 / S))); patch.append(w); x[w] += cx - u; z[w] += cz - v; y_[w] = lv
    keep, thing = [], []
    for n in CHUNKS:                                          # only what is near the ground can touch it
        if n == 'meadow': continue
        q, t = load(n); c = q.mean(1); i = np.clip(((c[:, 0] - X0) / S).astype(int), 0, W - 1); j = np.clip(((c[:, 2] - Z0) / S).astype(int), 0, H - 1); far = np.ptp(q[..., [0, 2]], 1).max(1) > .8
        ok = far | (q[..., 1].min(1) < start[j, i] + R)
        for cx, cz, lv in LOFTS: ok |= (abs(c[:, 0] - cx) < 5.5) & (abs(c[:, 2] - cz) < 5.5) & (q[..., 1].min(1) < lv + 4.4)
        keep.append(q[ok]); thing.append(t[ok])
    thing = np.concatenate(thing); on = np.zeros(base.shape, bool); low = np.concatenate(keep); print('faces', len(low), flush=True); ALL = scene(low); HIGH = np.empty_like(base)
    for w, (_, _, lv) in zip(patch, LOFTS): h = down(ALL, x[w], z[w], np.full(x[w].shape, lv + 4.3))[0]; h = h[(h > lv + 2) & (h < lv + 4.2)]; n, e = np.histogram(h, 440); f = e[n.argmax()]; start[w] = f + .30; base[w] = f; print('loft at', round(float(f - lv), 2))
    under = np.cross(low[:, 1] - low[:, 0], low[:, 2] - low[:, 0])[:, 1] < 0
    for c in range(0, H, 200):
        w = slice(c, c + 200); h, p = down(ALL, x[w], z[w], start[w]); h0, first = h, (p >= 0) & thing[p]
        for _ in range(4):                                    # it began inside something, a bed's rail say, and came to the underside of that: on down to what is stood on
            go = (p >= 0) & under[p] & (h > base[w] + .02 if h is h0 else True)
            if not go.any(): break
            h2, p2 = down(ALL, x[w], z[w], np.where(go, h - .002, start[w])); ok = go & (p2 >= 0) & (h2 > base[w] - .1); h, p = np.where(ok, h2, h), np.where(ok, p2, -1)
        on[w] = first & (np.abs(h - h0) < .06); HIGH[w] = np.where(np.isnan(h), base[w], h)
    c = low.reshape(-1, 3, 3); e = np.linalg.norm(c - c[:, [1, 2, 0]], axis=2).max(1); NEAR = np.zeros(base.shape, bool)          # and only where something stands is there any need to look
    for k in range(1, 60):
        q = c[(np.ceil(e / .10).clip(1, 59) == k)]
        if len(q) == 0: continue
        for a in range(k + 1):
            for b in range(k + 1 - a):
                p = q[:, 0] + (q[:, 1] - q[:, 0]) * (a / k) + (q[:, 2] - q[:, 0]) * (b / k); i = ((p[:, 0] - X0) / S).astype(int); j = ((p[:, 2] - Z0) / S).astype(int); ok = (i >= 0) & (i < W) & (j >= 0) & (j < H); i, j, y = i[ok], j[ok], p[ok, 1]; t = y - HIGH[j, i]; t = (t > .025) & (t < R); NEAR[j[t], i[t]] = True
    NEAR = maximum_filter(NEAR, int(R / S) * 2 - 3)
    for w in patch: NEAR[w] = True
    print('looking at %.0f%%' % (NEAR.mean() * 100), flush=True); F = np.ones(base.shape, 'f4')
    with Pool(int(os.environ.get('JOBS', 3))) as pool:
        for j, i, v in pool.imap_unordered(part, [range(a, min(a + 81, H)) and slice(a, min(a + 81, H)) for a in range(0, H, 81)]): F[j, i] = v
    F = gaussian_filter(F, .7); wide = gaussian_filter(F, .40 / S); F = np.clip(F / (1 - .6 * (1 - wide)), 0, 1) ** 1.9; F *= 1 - .75 * np.exp(-(distance_transform_edt(~on) * S / .045) ** 1.3)          # the long dark at the foot of a house is in the corners already
    k = distance_transform_edt(on, return_distances=False, return_indices=True); HIGH = HIGH[k[0], k[1]]          # under a thing, the ground beside it: its own top is no part of this
    HIGH = minimum_filter(HIGH, 3); y = np.clip((HIGH - LOW) / 40 * 65535, 0, 65535).astype(int); Image.fromarray(np.stack([(F * 255).round().astype(int), FLAT, y >> 8, y & 255], -1).astype('uint8'), 'RGBA').save('../build/touch.png'); print('touch', F.min(), (F < .8).mean())
