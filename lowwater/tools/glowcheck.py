"""Where would a thing you hold glow, or go black? It takes its light from a coarse volume, and what stands round it was lit point by point.
Goes a hand's breadth off every surface of the town and asks both, the volume as shaders/held.gdshader does.
cd tools && python3 glowcheck.py [how many times out = 2.5]"""
import json, sys
import numpy as np
from PIL import Image
import thin

OUT = float(sys.argv[1]) if len(sys.argv) > 1 else 2.5; h, b = thin.read('../build/town.bin'); fm = np.memmap('../build/town.bin', 'u1', 'r'); mk = json.load(open('../build/town.json')); g = mk['probe']; lo, st, n = (np.array(g[k], float) for k in ('lo', 'step', 'n')); n = n.astype(int)
air = (np.asarray(Image.open('../build/probe.png'), float) / 255).reshape(n[1], n[2], n[0], 3)          # its roots: the picture is read halfway between two of them, and squared after

ROOMS = [((1.2, -17.6, 7.35, 4.1), (-17.6, -8.0)), ((-9.6, -17.2, 2.1, 2.1), (-17.6, 3.0))]          # as in game/world.gd
for l in mk['lots']:
    for k in ('school', 'bakery', 'blue', 'apothecary', 'mill'):
        o = mk['rooms'][k]
        if abs(o[0] - l[0]) + abs(o[2] - l[1]) < .1: t = abs(l[5] % 180) > 45; ROOMS.append(((l[0], l[1], (l[4] if t else l[3]) / 2 - .35, (l[3] if t else l[4]) / 2 - .35), (l[2] - .1, l[2] + (8.7 if k == 'mill' else 6.5))))


def volume(p, nn):
    at = p + nn * .1; ins = np.zeros(len(p))
    for (x, z, u, v), (y0, y1) in ROOMS:
        k = np.clip((np.minimum(u - abs(p[:, 0] - x), v - abs(p[:, 2] - z)) + .35) / .35, 0, 1); k = k * k * (3 - 2 * k) * (p[:, 1] > y0) * (p[:, 1] < y1); ins = np.maximum(ins, k)
        for a, c, r in ((0, x, u), (2, z, v)):
            e0 = lo[a] + (np.ceil((c - r + .15 - lo[a]) / st[a] - .5) + .5) * st[a]; e1 = lo[a] + (np.floor((c + r - .15 - lo[a]) / st[a] - .5) + .5) * st[a]; at[:, a] += (np.clip(at[:, a], e0, e1) - at[:, a]) * k
        f = lo[1] + (np.ceil((y0 + .2 - lo[1]) / st[1] - .5) + .5) * st[1]; at[:, 1] += (np.maximum(at[:, 1], f) - at[:, 1]) * k
    q = (at - lo) / st - .5; q = np.clip(q, 0, n - 1.001); i = q.astype(int); f = q - i; o = 0
    for c in range(8): d = np.array([c & 1, c >> 1 & 1, c >> 2]); j = i + d; o = o + air[j[:, 1], j[:, 2], j[:, 0]] * np.prod(np.where(d, f, 1 - f), 1)[:, None]
    o = o ** 2; t = np.clip((p[:, 1] + 9) / 4, 0, 1); t = t * t * (3 - 2 * t) * (p[:, 2] > -80) * (1 - ins); return o + (np.array([1., .1, 0]) - o) * t[:, None], ins


A = []
for k, z in h['parts'].items():
    if k.startswith(('lite', 'cast', 'shore', 'shade', 'meadow')): continue
    r = lambda q, w: np.frombuffer(fm[b + z[q][0]:b + z[q][0] + z[q][1]].tobytes(), '<f4').reshape(-1, w)
    p, nn, uv = r('p', 3), r('n', 3), r('uv', 2); A.append(np.concatenate([p, nn, uv], 1)[::7])
A = np.concatenate(A).astype(float); p, nn, uv = A[:, :3], A[:, 3:6], A[:, 6:]; near = p + nn * .35; got, ins = volume(near, nn)
m_ = np.asarray(Image.open('../build/touch.png')).astype(int); rise = lambda x, z: (lambda c: p[:, 1] - ((c[:, 2] * 256 + c[:, 3]) * 40 / 65535 - 30))(m_[np.clip(((z + 98) / .05).astype(int), 0, m_.shape[0] - 1), np.clip(((x + 62) / .05).astype(int), 0, m_.shape[1] - 1)]); up = rise(near[:, 0], near[:, 2]); reach = (up > .2) & (up < 2.3)          # within arm's reach of somebody on the ground
import touch
for i, (x, z, y) in enumerate(touch.LOFTS): up = p[:, 1] - y - 3; reach |= (abs(p[:, 0] - x) < 4.6) & (abs(p[:, 2] - z) < 4.6) & (up > .2) & (up < 2.3)
reach |= (abs(p[:, 0] + 9.6) < 2.2) & (abs(p[:, 2] + 17.2) < 2.2) & (p[:, 1] < 2.5)
ok = (abs(p[:, 0]) < 46) & (p[:, 2] > -97) & (p[:, 2] < 52) & ((uv[:, 0] > 1e-3) | (uv[:, 1] > 1e-3)) & (nn[:, 1] > -.3) & reach
paint = lambda s, bounce: 1.25 * (s * (.55 + .45 * s) + .42 * np.sqrt(np.maximum(s, 0)) * (1 - s) ** 2) * .5 + bounce * 1.9 * .35          # about what paint() makes of the two
a, c = paint(uv[:, 0], uv[:, 1]), paint(got[:, 0], got[:, 1]); q = np.log((c + .01) / (a + .01)); cell = np.floor(p / [2., 1.5, 2.]).astype(int); key, back, cnt = np.unique(cell[ok], axis=0, return_inverse=True, return_counts=True); back = back.ravel()
med = np.array([np.median(x) for x in np.split(q[ok][np.argsort(back, kind='stable')], np.cumsum(cnt)[:-1])]); room = np.bincount(back, ins[ok]) / cnt; hi = np.bincount(back, c[ok]) / cnt; lo_ = np.bincount(back, a[ok]) / cnt
print('cells', len(key), ' median ratio, tenths:', np.exp(np.quantile(med, np.linspace(0, 1, 11))).round(2))
for name, w in (('GLOWS', med > np.log(OUT)), ('BLACK', med < -np.log(OUT))):
    w &= cnt > 12; print(name, w.sum(), 'indoors', (w & (room > .5)).sum())
    for i in sorted(np.flatnonzero(w), key=lambda i: -abs(med[i]))[:26]: print('  ', ((key[i] + .5) * [2., 1.5, 2.]).round(1), 'x%.1f' % np.exp(med[i]), 'round it %.3f, in the hand %.3f' % (lo_[i], hi[i]), 'indoors' if room[i] > .5 else '')
