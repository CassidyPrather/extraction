"""Is anything that is screwed to a wall under its plaster? Looks at the fronts of all that fronts.py and gables.py lay, sample by sample, for something in the way just before them.
python3 whence.py h_middle ...; CACHE=../build/whence python3 sunk.py h_middle ..."""
import sys, os, pickle, collections
import numpy as np
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh
from kit import *
here = os.path.dirname(os.path.abspath(__file__)); cache = os.environ.get('CACHE', here + '/../build/whence'); rng = np.random.default_rng(2)
for name in sys.argv[1:] or ['h_upper', 'h_middle', 'h_square', 'h_lower', 'h_west', 'h_quay']:
    m = pickle.load(open(f'{cache}/{name}.mesh', 'rb'))[1]; by = pickle.load(open(here + f'/../build/whence/{name}.by', 'rb')); by = by[0] if len(by) != len(m.P) and len(by) < 4 else by
    fit = [i for i in range(len(m.P)) if len(m.P[i]) and by[i].startswith(('fronts', 'gables', 'rooms', 'props', 'kit')) and ('fronts:' in by[i] or 'gables:' in by[i])]; mine = np.zeros(len(m.P), bool); mine[fit] = True
    wall = [i for i in range(len(m.P)) if len(m.P[i]) and not mine[i] and int(m.K[i][0]) in (PLASTER, STONE, ASHLAR)]; W = np.concatenate([m.P[i] for i in wall]).astype('f4'); s = rs.EmbreeScene(); TriangleMesh(s, W); out = collections.Counter(); at = {}
    for i in fit:
        T, N = m.P[i], m.N[i].mean(1); a = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2; k = (np.abs(N[:, 1]) < .5) & (a > 1e-6)
        if not k.any(): continue
        T, N, a = T[k], N[k], a[k]; f = rng.choice(len(T), 60, p=a / a.sum()); u = rng.random((60, 2)); g = u.sum(1) > 1; u[g] = 1 - u[g]; p = T[f, 0] + (T[f, 1] - T[f, 0]) * u[:, :1] + (T[f, 2] - T[f, 0]) * u[:, 1:]
        h = s.run((p + N[f] * 1e-4).astype('f4'), N[f].astype('f4'), output=1); g = h['primID']; Q = np.cross(W[:, 1] - W[:, 0], W[:, 2] - W[:, 0])[g] if (g >= 0).any() else np.zeros((60, 3)); hid = (g >= 0) & (h['tfar'] < .03) & ((Q * N[f]).sum(1) > 0)
        if hid.sum() > 3: q = by[i].split()[:2]; q = ' '.join(q); out[q] += hid.mean(); at.setdefault(q, []).append((round(float(hid.mean()), 2), tuple(np.round(p[hid].mean(0), 2))))
    print(name, len(fit), 'fittings'); [print('   ', q, round(v, 1), 'of', len(at[q]), sorted(at[q])[-1]) for q, v in out.most_common(14)]
