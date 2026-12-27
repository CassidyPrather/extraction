"""Things that are wrong whatever your taste: props pushed through one another, left in
the air, sunk in the ground, and finds that don't rest on anything.
cd tools && python3 check.py        reads what town.py last built (../build/cache)"""
import json, pickle, sys
import numpy as np
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh
from town import CHUNKS, HALLS, WEED

def cast(scene, o, d): r = scene.run(o.astype('f4'), d.astype('f4'), output=1); return r['primID'], r['tfar']
def scene(P): s = rs.EmbreeScene(); TriangleMesh(s, P.astype('f4')); return s

parts, names = [], []                                      # one entry a piece of the town, tagged ones apart
things = []
for n in CHUNKS:
    if n in ('shore', 'meadow'): continue
    m = pickle.load(open(f'../build/cache/{n}.mesh', 'rb'))[1]; owner = np.full(len(m.P), -1)
    for t, a, b in m.tags:
        if t == 'shades': continue
        if t.startswith('house') and any(x >= a and y <= b and x != a for _, x, y in m.tags): pass
        things.append([t, n]); owner[a:b] = np.where(owner[a:b] < 0, len(things) - 1, owner[a:b])       # inner tags were added first
    for i, P in enumerate(m.P):
        if m.K[i][0] == WEED: continue
        parts.append(P); names.append(np.full(len(P), owner[i] if owner[i] >= 0 else -1 - list(CHUNKS).index(n)))
P = np.concatenate(parts); LO, HI = P.min(1), P.max(1); own = np.concatenate(names); bad = 0
who = lambda k: ' '.join(things[k]) if k >= 0 else list(CHUNKS)[-1 - k]
for k, (t, n) in enumerate(things):
    if t.startswith('house'): continue
    if t == 'boatname': continue          # paint
    hung = t in ('chandelier', 'herbs', 'waterwheel', 'millrace', 'skiff', 'hull')
    me = P[own == k]
    if not len(me): continue
    lo, hi = me.min((0, 1)), me.max((0, 1)); near = (own != k) & (HI[:, 0] > lo[0] - .3) & (LO[:, 0] < hi[0] + .3); w = np.flatnonzero(near); near = w[((HI[w] > lo - .3) & (LO[w] < hi + .3)).all(1)]; c = (lo + hi) / 2
    rest, ro = P[near], own[near]
    if not len(rest): print('ALONE', t, np.round(c, 1)); bad += 1; continue
    e = np.concatenate([me[:, [0, 1]], me[:, [1, 2]], me[:, [2, 0]]]); L = np.linalg.norm(e[:, 1] - e[:, 0], axis=1); e = e[(L > .02) & (e[..., 1].min(1) > lo[1] + .05)]; L = np.linalg.norm(e[:, 1] - e[:, 0], axis=1)
    sc = scene(rest); hit, far = cast(sc, e[:, 0], (e[:, 1] - e[:, 0]) / L[:, None]); h = (hit >= 0) & (far < L - .004) & (far > .004)
    OK = dict(bollard=('ground', 'props'), wash_pole=('props',), stove=('house', 'boathouse'), oven=('house',), spindle=('house', 'plank'), herbs=('house',), waterwheel=('millrace',), millrace=('house', 'ground', 'waterwheel', 'props'))
    if h.sum() > 2 and not all(who(q).startswith(OK.get(t, ('-',))) for q in ro[hit[h]]):
        by = {}
        for q in ro[hit[h]]: by[who(q)] = by.get(who(q), 0) + 1
        print('THROUGH', t, np.round(c, 1), dict(sorted(by.items(), key=lambda x: -x[1])[:4])); bad += 1
    foot = me.reshape(-1, 3); foot = foot[foot[:, 1] < lo[1] + .012]; o = foot + (0, .30, 0)
    hit, far = cast(sc, o, np.broadcast_to([0, -1.0, 0], o.shape)); gap = np.where(hit >= 0, far - .30, 9)
    if gap.min() > .02 and t != 'bollard' and not hung: print('FLOATS', t, np.round(c, 1), 'by %.3f' % gap.min()); bad += 1
    if gap.max() < (-.09 if t == 'spindle' else -.06) and t not in ('lamp', 'well', 'wash_pole', 'bollard'): print('SUNK', t, np.round(c, 1), 'by %.3f' % -gap.max()); bad += 1
sc = scene(P); marks = json.load(open('../build/town.json'))
for k, v in marks['finds'].items():
    o = np.array([[v[0] + a, v[1] + .15, v[2] + b] for a in (-.03, .03) for b in (-.03, .03)]); hit, far = cast(sc, o, np.broadcast_to([0, -1.0, 0], o.shape)); g = far - .15
    if (hit < 0).any() or abs(np.median(g)) > .012: print('FIND', k, 'gaps', np.round(g, 3), who(own[hit[0]])); bad += 1
for x, z, base, w, d, yaw, seed in marks['lots']:                    # walk round every house: do its walls reach the ground?
    a = np.radians(yaw); X, Z = np.array([np.cos(a), 0, -np.sin(a)]), np.array([np.sin(a), 0, np.cos(a)]); worst = 0
    for side, along, L, D in ((Z, X, w, d), (-Z, X, w, d), (X, Z, d, w), (-X, Z, d, w)):
        o = np.array([x, base + .7, z]) + side * (D / 2 + .16) + along * np.linspace(-L / 2 + .15, L / 2 - .15, 25)[:, None]; hit, far = cast(sc, o, np.broadcast_to([0, -1.0, 0], o.shape))
        q = np.stack([o + side * .25 - np.array([0, 1.0, 0]) * (far - f)[:, None] for f in (.05, .3, .6, 1.0)], 1); hit, far = cast(sc, q.reshape(-1, 3), np.broadcast_to(-side, (100, 3)).copy()); open_ = (far.reshape(25, 4) > .95) | (hit.reshape(25, 4) < 0)
        n = open_.sum(1); n[n == 4] = 0; n = np.minimum(n, np.maximum(np.r_[0, n[:-1]], np.r_[n[1:], 0])); k = n.argmax()          # open all the way up is a doorway, one alone a chink in a door
        if [0, .05, .3, .6][n[k]] > worst: worst = [0, .05, .3, .6][n[k]]; where = o[k]
    if worst > .05: print('HANGS  house', seed, (round(x, 1), round(z, 1)), 'open at the foot by %.2f or more' % worst, 'at', where.round(1)); bad += 1
crossed = {}
for q in marks.get('panes', []):                     # nothing is nailed up across a window, inside or out
    c, out = np.array(q[:3]), np.array(q[3:6]); out = out - c; along = np.cross([0, 1.0, 0], out); g = np.array([(a, b) for a in np.linspace(-.42, .42, 9) for b in np.linspace(-.42, .42, 11)])
    for s, reach in ((1, .45), (-1, .40)):
        o = c + along * (g[:, :1] * q[6]) + np.array([0, 1.0, 0]) * (g[:, 1:] * q[7]) + out * s * .06; hit, far = cast(sc, o, np.broadcast_to(out * s, o.shape)); h = own[hit[(hit >= 0) & (far < reach)]]
        for k in np.unique(h[h >= 0]):
            if (h == k).sum() > 4 and not things[k][0].startswith('house'): crossed[(who(k), tuple(c.round(1)))] = (h == k).sum()
for (k, c), n in crossed.items(): print('ACROSS a window:', k, c, '%d%% of it' % n); bad += 1
grown = 0
for n in CHUNKS:                                     # and nothing grows indoors, but up by the roof
    if n in ('shore', 'meadow'): continue
    m = pickle.load(open(f'../build/cache/{n}.mesh', 'rb'))[1]
    for K, V in zip(m.K, m.P):
        if K[0] != WEED: continue
        c = V.mean(1)
        for x, z, base, w, d, yaw, seed in marks['lots']:
            if not any(np.hypot(x - q[0], z - q[1]) < 1.5 for q in HALLS): continue          # shut: nobody will ever know
            if yaw % 180: w, d = d, w
            grown += int(((np.abs(c[:, 0] - x) < w / 2 - .45) & (np.abs(c[:, 2] - z) < d / 2 - .45) & (c[:, 1] > base + .05) & (c[:, 1] < base + 2.2)).sum())
if grown: print('GROWS indoors:', grown, 'leaves'); bad += 1
print(len(things) + len(marks['lots']), 'things looked at,', bad, 'wrong'); sys.exit(bad > 0)
