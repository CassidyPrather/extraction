"""Does everything really stand on something, with its weight over what it stands on? Lists each named thing with air under it, or that would topple, or with one side off the ground.
cd tools && python3 stands.py [contact in m] [views_out.json]        reads what town.py last built (../build/cache). Things that hang or are fixed to a wall are listed too: use your eyes"""
import json, pickle, sys
import numpy as np
from scipy.spatial import ConvexHull, QhullError
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh

WEED = 6; UP = np.array([0, 1, 0], 'f4'); UPRIGHT = ('lamp', 'stall', 'pew', 'bed', 'lectern', 'wash_pole', 'busstop')
MOVES = dict(props=('barrel', 'crate', 'bench', 'chair', 'lamp', 'trestle', 'hull', 'stall'), boathouse=('barrel', 'crate', 'chair', 'bed'), civic=('pew',))
def first(s, o, d): r = s.run(o.astype('f4'), np.broadcast_to(d, o.shape).astype('f4'), output=1); return r['primID'], r['tfar']
HELD = {}
def scene(q): s = rs.EmbreeScene(); q = np.ascontiguousarray(q, 'f4'); HELD[id(s)] = q, TriangleMesh(s, q), s; return s          # the scene only borrows them
def soup(m, skip=()): return np.concatenate([np.asarray(P, 'f4') for i, P in enumerate(m.P) if len(P) and m.K[i][0] != WEED and i not in skip])
def below(q, step=60):
    """The underside of a thing: points on it that see straight down past the rest of it."""
    lo, hi = q.min((0, 1)), q.max((0, 1)); w = hi - lo; k = max(.008, float(max(w[0], w[2])) / step); X, Z = np.meshgrid(np.arange(lo[0] + k / 2, hi[0], k), np.arange(lo[2] + k / 2, hi[2], k))
    o = np.stack([X.ravel(), np.full(X.size, lo[1] - .1), Z.ravel()], 1).astype('f4'); h, f = first(scene(q), o, UP); o = o[h >= 0]; o[:, 1] = lo[1] - .1 + f[h >= 0]; return o, k

def settle(name, m, land):
    """Streets roll and boards lie uneven: lean each thing with the ground it was put on, and let it down until its feet are on it. land: what's there already."""
    top = [(t, a, b) for t, a, b in m.tags if t in MOVES[name] and b > a and not any(c <= a and b <= d and (c, d) != (a, b) and not t2.startswith('shades') for t2, c, d in m.tags)]
    low = lambda r: min(p[..., 1].min() for p in m.P[r[1]:r[2]] if len(p)); hulls = [r for r in top if r[0] == 'hull']; groups = []
    mid = lambda r: np.mean([p.mean((0, 1)) for p in m.P[r[1]:r[2]]], 0)
    for r in sorted(top, key=low):                            # a hull goes with the trestles under it
        if r[0] == 'hull': continue
        g = next((g for g in groups if r[0] == 'trestle' and g[0][0] == 'trestle' and np.linalg.norm(mid(g[0]) - mid(r)) < 4), None)
        if g: g.append(r)
        else: groups.append([r])
    for g in groups:
        if g[0][0] == 'trestle': g += [h for h in hulls if np.linalg.norm(mid(h) - mid(g[0])) < 4]
    mine = {i for g in groups for r in g for i in range(r[1], r[2])}; floor = [land, soup(m, mine)] if land is not None else [soup(m, mine)]; sc = scene(np.concatenate(floor)); done = []; n = 0; log = []
    for g in groups:
        ids = [i for r in g for i in range(r[1], r[2])]; q = np.concatenate([np.asarray(m.P[i], 'f4') for r in g if r[0] != 'hull' for i in range(r[1], r[2]) if len(m.P[i])]); o, k = below(q, 60 if len(g) == 1 else 200); o = o[o[:, 1] < o[:, 1].min() + .02]
        y = np.full(len(o), -999.); p = o.copy(); p[:, 1] += .40 if g[0][0] in UPRIGHT else .12
        for s in [sc] + done:
            h, f = first(s, p, -UP); y = np.where(h >= 0, np.maximum(y, p[:, 1] - f), y)
        d = y - o[:, 1]; ok = np.abs(d) < .12
        if ok.sum() < 6: continue
        o, d = o[ok], d[ok]; c = o.mean(0); A = np.column_stack([np.ones(len(o)), o[:, 0] - c[0], o[:, 2] - c[2]]); w = np.array([np.median(d), 0, 0])
        if g[0][0] not in UPRIGHT and name == 'props' and min(np.ptp(o[:, 0]), np.ptp(o[:, 2])) > .2: w = np.linalg.lstsq(A, d, rcond=None)[0]; w[1:] *= min(1, .07 / max(np.hypot(*w[1:]), 1e-9))
        e = d - A @ w; drop = float(np.clip(w[0] + np.quantile(e, .12), -.10, .01)); u = np.array([-w[1], 1, -w[2]]); u /= np.linalg.norm(u); v = np.cross(UP, u); s_ = np.linalg.norm(v); K = np.array([[0, -v[2], v[1]], [v[2], 0, -v[0]], [-v[1], v[0], 0]]); R = np.eye(3) + K + K @ K / (1 + u[1])
        def go(P): return (np.asarray(P) - c) @ R.T + c + (0, drop, 0)
        for i in ids: m.P[i] = go(m.P[i]).astype(m.P[i].dtype); m.N[i] = (np.asarray(m.N[i]) @ R.T).astype(m.N[i].dtype)
        for i, z in m.proxy:
            if i in ids: z[0] = go(z[0])
        done.append(scene(np.concatenate([np.asarray(m.P[i], 'f4') for i in ids if len(m.P[i])]))); n += 1; log.append((g[0][0], c.round(2).tolist(), round(drop * 1000), round(float(np.degrees(np.arcsin(s_))), 1), round(float(np.quantile(-d, .98)) * 1000), round(float(np.quantile(-(e + w[0] - drop), .98)) * 1000)))
    HELD.clear(); print(name, n, 'things let down onto their feet', flush=True); return log


if __name__ == '__main__':
    from town import CHUNKS
    touch = float(sys.argv[1]) if len(sys.argv) > 1 else .012; T, piece, items = [], [], []; n = 0
    for c in CHUNKS:
        m = pickle.load(open(f'../build/cache/{c}.mesh', 'rb'))[1]
        for t, a, b in m.tags:
            if not t.startswith(('house', 'shades')) and b > a: items.append((c, t, n + a, n + b))
        for i, P in enumerate(m.P):
            if len(P) and m.K[i][0] != WEED: T.append(np.asarray(P, 'f4')); piece.append(np.full(len(P), n + i))
        n += len(m.P)
    T, piece = np.concatenate(T), np.concatenate(piece); full = rs.EmbreeScene(); TriangleMesh(full, T)
    out = []
    for c, t, a, b in items:
        q = T[np.searchsorted(piece, a):np.searchsorted(piece, b)]
        if len(q) < 4: continue
        lo, hi = q.min((0, 1)), q.max((0, 1)); w = hi - lo
        if max(w) > 6: continue
        o, k = below(q); under = o[:, 1].copy()
        p = o.copy(); p[:, 1] = under + .15; gap = np.full(len(p), 9.); live = np.arange(len(p))          # down from just above its underside, past itself
        for _ in range(12):
            h, f = first(full, p[live], -UP); y = p[live, 1] - f; mine = (h >= 0) & (piece[h] >= a) & (piece[h] < b); hit = (h >= 0) & ~mine; gap[live[hit]] = np.maximum(under[live[hit]] - y[hit], -1)
            p[live, 1] = y - 1e-4; live = live[mine]
            if not len(live): break
        g = np.cross(q[:, 1] - q[:, 0], q[:, 2] - q[:, 0]); s = np.linalg.norm(g, axis=1); mid = (q.mean(1) * s[:, None]).sum(0) / s.sum(); on = o[gap < touch][:, [0, 2]]
        if not len(on):
            if gap.min() < 8 or t in ('herbs', 'chandelier'): out.append((float(gap.min()), 'air', c, t, mid, w))
            continue
        on = np.concatenate([on + e for e in np.array([(-k, -k), (k, -k), (k, k), (-k, k)]) / 2]); hull = ConvexHull(on).equations; over = float((hull[:, :2] @ mid[[0, 2]] + hull[:, 2]).max())
        feet = (under < lo[1] + .02) & (gap < 1); lift = float(np.quantile(gap[feet], .98)) if feet.any() else 0
        if over > .01: out.append((lift, 'topple', c, t, mid, w)); continue
        if lift > .025: out.append((lift, 'uneven', c, t, mid, w))
    print(len(items), 'things,', len(out), 'to look at'); out.sort(key=lambda r: (r[1], r[3], -r[0])); V, seen = {}, {}
    for v, why, c, t, mid, w in out:
        seen[why, t] = seen.get((why, t), 0) + 1; print(f'{why:6s} {v * 1000:6.0f} mm  {t:14s} {c:10s} {mid.round(2)} size {w.round(2)}')
        if seen[why, t] <= 2: V[f'{why[0]}_{t}_{seen[why, t]}'.replace(' ', '_')] = dict(eye=(mid + np.array([.8, .4, .9]) * max(float(max(w)) * 1.1, .35)).tolist(), look=mid.tolist(), evening=.2, water=-30.0, wet=-14.0, fov=55)
    if len(sys.argv) > 2: json.dump(V, open(sys.argv[2], 'w'))
