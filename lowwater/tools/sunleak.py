"""Where does the sun come in that shouldn't? The sun is stopped by a plainer copy of the town, its walls set back a hand.
This looks for places indoors that the copy lets light reach and the town itself doesn't, not even a hand to either side.
python3 sunleak.py [n points [level]]     level: 0 as built, 1 thinned, 2 and up the versions for further off"""
import sys, re, os, pickle
import numpy as np, thin
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh
here = os.path.dirname(os.path.abspath(__file__)); B = here + '/../build/'; count = int(sys.argv[1]) if len(sys.argv) > 1 else 200000; rng = np.random.default_rng(3)
src = open(here + '/../game/world.gd').read(); E = [float(x) for x in re.findall(r'elev = ([-0-9.]+)', src)]; when = [float(x) for x in re.findall(r'^\t\[([0-9.]+), \{zen', src, re.M)]
def scene(T): s = rs.EmbreeScene(); TriangleMesh(s, T.astype('f4')); return s
real, name, tri = [], [], []
for n in ('civic', 'h_square', 'h_middle', 'h_upper', 'h_lower', 'h_quay', 'h_west', 'props', 'walls', 'boathouse', 'ground'):
    m = pickle.load(open(f'{B}cache/{n}.mesh', 'rb'))[1]; tag = np.full(len(m.P), '-', object)
    for t, a, b in sorted(m.tags, key=lambda t: t[1] - t[2]): tag[a:b] = t
    for i, p in enumerate(m.P):
        if m.K[i][0] in (6, 9): continue                      # not weed, and not glass
        real.append(p); name.append((n, i, tag[i], int(m.K[i][0]), p.reshape(-1, 3).min(0).round(2).tolist(), p.reshape(-1, 3).max(0).round(2).tolist())); tri.append(len(p))
R = np.concatenate(real); who = np.repeat(np.arange(len(real)), tri); sr = scene(R)
level = int(sys.argv[2]) if len(sys.argv) > 2 else 0; F = B + ('town_thin.bin' if level else 'town.bin'); hd, b = thin.read(F); fm = np.memmap(F, 'u1', 'r'); g = lambda z, k, ty: np.frombuffer(fm[b + z[k][0]:b + z[k][0] + z[k][1]].tobytes(), ty)
pick = lambda z: ['i', *sorted(k for k in z if re.fullmatch(r'l\d', k))][:max(level, 1)][-1]
cast = [g(z, 'p', '<f4').reshape(-1, 3)[g(z, pick(z), '<i4').reshape(-1, 3)] for k, z in hd['parts'].items() if k.startswith('cast')]; sc = scene(np.concatenate(cast)); print('level', level, 'worst mistake', max((z.get('errs') or [0])[:max(level - 1, 0)][-1:] or [0] for k, z in hd['parts'].items() if k.startswith('cast')), sum(len(c) for c in cast), 'triangles')
# places in the rooms you can walk into, with some room in front of them
HALLS = eval(re.search(r'^HALLS = (\[.*?\])', open(here + '/town.py').read(), re.M)[1])
f = np.cross(R[:, 1] - R[:, 0], R[:, 2] - R[:, 0]); L = np.linalg.norm(f, axis=1); f /= L[:, None] + 1e-12; c_ = R.mean(1); L = L * np.any([(np.abs(c_[:, 0] - x) < u + 1) & (np.abs(c_[:, 2] - z) < v + 1) for x, z, u, v in HALLS], 0); j = rng.choice(len(R), count * 4, p=L / L.sum()); u = np.sort(rng.random((len(j), 2)), 1); p = R[j, 0] * u[:, :1] + R[j, 1] * (u[:, 1:] - u[:, :1]) + R[j, 2] * (1 - u[:, 1:])
N = f[j]; w = np.any([(np.abs(p[:, 0] - x) < u - .30) & (np.abs(p[:, 2] - z) < v - .30) for x, z, u, v in HALLS], 0); p, N = p[w], N[w]
for s in (1, -1):                                             # whichever side of it is a room
    q = (p + N * s * .03).astype('f4'); far = lambda d, o=q: sr.run(o, np.broadcast_to(np.float32(d), o.shape).copy(), query='DISTANCE')
    up = far((0, 1, 0)); hor = sum((far((np.cos(a), .05, np.sin(a))) < 12).astype(int) for a in np.radians(np.arange(0, 360, 45))); ok = (up < 9) & (hor >= 7) & (sr.run(q, (N * s).astype('f4'), query='DISTANCE') > .5)
    if s == 1: a_, q_, n_ = ok, q, N
    else: q_ = np.r_[q_[a_], q[ok]]; n_ = np.r_[n_[a_], -N[ok]]
name_ground = np.array([n[0] == 'ground' for n in name]); print(len(q_), 'places indoors')
for ev in (0, .3) if level else (0, .1, .2, .3, .4, .5):
    el = np.radians(np.interp(ev, when, E)); th = np.arctan2(.39, .88) + max(el, 0); h = np.array([-np.cos(th), np.sin(th)]) * np.cos(el); S = np.array([h[0], np.sin(el), h[1]]); face = n_ @ S > .06; o, n = q_[face], n_[face]; D = np.broadcast_to(S, o.shape).astype('f4')
    lit = np.asarray(sc.run(o, D.copy(), query='OCCLUDED')) < 0; o, n, D = o[lit], n[lit], D[lit]; side = np.cross(n, S); side /= np.linalg.norm(side, axis=1)[:, None]; other = np.cross(n, side); bad = np.ones(len(o), bool)
    for a in range(9):
        w = o + (side * np.cos(a * np.pi / 4) + other * np.sin(a * np.pi / 4)) * (.14 if a else 0); bad &= np.asarray(sr.run(w.astype('f4'), D.copy(), query='OCCLUDED')) >= 0
    x = o[bad]; hit = sr.run(x, D[bad].copy(), output=1); up = name_ground[who[hit['primID']]]; x = x[~up]; hit = {k: v[~up] for k, v in hit.items()}; bad = np.ones(len(x), bool)          # below the street nobody sees
    print(f'evening {ev}: {lit.sum()} lit, {bad.sum()} wrongly')
    if not len(x): continue
    c = np.round(x / 1.0); u, inv, k = np.unique(c, axis=0, return_inverse=True, return_counts=True); inv = inv.reshape(-1)
    for i in np.argsort(-k)[:9]:
        w = np.flatnonzero(inv == i); stop = np.bincount(who[hit['primID'][w]]).argmax(); print('   ', k[i], 'near', x[w].mean(0).round(2), 'should be stopped by', name[stop])
