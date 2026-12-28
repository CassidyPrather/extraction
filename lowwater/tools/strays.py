"""Do the small loose things start where there is room for them, on something? Reads where game/odd.gd and the laid tables put them, and what town.py last built.
cd tools && [CACHE=../build/whence] python3 strays.py"""
import json, math, os, pickle, re
import numpy as np
from town import CHUNKS
from stands import WEED, scene

T, who = [], []
for c in CHUNKS:
    if c in ('meadow', 'shore'): continue
    m = pickle.load(open(f'{os.environ.get("CACHE", "../build/cache")}/{c}.mesh', 'rb'))[1]; tag = np.array([c] * len(m.P), object)
    for t, a, b in m.tags: tag[a:b] = t
    for i, P in enumerate(m.P):
        if len(P) and m.K[i][0] != WEED: T.append(np.asarray(P, 'f4')); who += [tag[i]] * len(P)
T = np.concatenate(T); s = scene(T); H = json.load(open('../build/things.json'))['hulls']; L = []
src = open('../game/odd.gd').read(); src = src[src.index('const PLACES'):src.index('const TIDY')]
for k, x, y, z, yaw, lies in re.findall(r'\["(\w+)", (-?[\d.]+), (-?[\d.]+), (-?[\d.]+), (-?\d+), (-?\d+)\]', src): L.append((k, (float(x), float(y), float(z)), float(yaw), float(lies)))
marks = json.load(open('../build/town.json')); marks = marks.get('marks', marks)['odds']
for k, v in marks.items(): p = v[0] if isinstance(v[0], list) else v; q = v[1] if isinstance(v[0], list) else None; L.append((k.split('~')[0], tuple(p[:3]), math.degrees(math.atan2(-(q[2] - p[2]), q[0] - p[0])) if q else 0., 0.))
bad = 0; done = []
for k, p, yaw, lies in L:
    if k not in H or k.startswith('stone'): continue
    a, b = math.radians(yaw), math.radians(lies); R = np.array([[math.cos(a), 0, math.sin(a)], [0, 1, 0], [-math.sin(a), 0, math.cos(a)]]) @ np.array([[math.cos(b), -math.sin(b), 0], [math.sin(b), math.cos(b), 0], [0, 0, 1]])
    V = np.array(H[k]) @ R.T; V = V - (0, V[:, 1].min(), 0) + p; mid = (V.min(0) + V.max(0)) / 2; W = mid + (V - mid) * .9; W[:, 1] = np.maximum(W[:, 1], p[1] + .006)
    i, j = np.triu_indices(len(W), 1); d = W[j] - W[i]; l = np.linalg.norm(d, axis=1); ok = l > .01; o, d, l = W[i][ok], (d[ok] / l[ok, None]), l[ok]
    r = s.run(o.astype('f4'), d.astype('f4'), output=1); h = (r['primID'] >= 0) & (r['tfar'] < l); r2 = s.run((mid[None] * (1, 0, 1) + (0, p[1] + .02, 0)).astype('f4'), np.array([[0, -1, 0]], 'f4'), output=1); gap = r2['tfar'][0] - .02 if r2['primID'][0] >= 0 else 9
    near = [n for n, q, z in done if np.all(np.abs(q - mid) < (z + np.ptp(V, 0)) / 2 - .012)]; done.append((k, mid, np.ptp(V, 0)))
    if h.mean() > .02 or abs(gap) > .008 or near: bad += 1; w = [who[q] for q in r['primID'][h]]; print(f'{k:8s} at {np.round(p, 2)}: in {max(set(w), key=w.count) if w else "-":12s} {h.mean():.0%}   above what it stands on by {gap * 1000:.0f} mm', 'in ' + ', '.join(near) if near else '')
print(len(L), 'things,', bad, 'to look at')
