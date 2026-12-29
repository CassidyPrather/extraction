"""How high does the shade stand? For every spot in town and eight heights of the evening sun: up to where the houses across
the way keep it off. The town itself has shadows for that; what the puddles and the lake show of it is drawn without, and looks
here (shaders/mirror.gdshaderinc). Two pictures side by side, four heights of the sun in each: how high, from LO to HI."""
import os, re, sys, numpy as np, thin
from PIL import Image
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh
here = os.path.dirname(os.path.abspath(__file__)); B = here + '/../build/'; N, R, LO, HI = 512, 64.0, -28.0, 12.0
SUN = (.5, 2, 4, 6, 8, 10, 12.5, 15)

def scene(want):
    hd, b = thin.read(B + 'town.bin'); f = np.memmap(B + 'town.bin', 'u1', 'r'); g = lambda z, k, ty: np.frombuffer(f[b + z[k][0]:b + z[k][0] + z[k][1]].tobytes(), ty)
    T = np.concatenate([g(z, 'p', '<f4').reshape(-1, 3)[g(z, 'i', '<i4').reshape(-1, 3)] for k, z in hd['parts'].items() if want(k)]); s = rs.EmbreeScene(); TriangleMesh(s, T.astype('f4')); return s

def main():
    s = scene(lambda k: k.startswith('cast') or k == 'ground'); c = (np.arange(N) + .5) / N * 2 * R - R; X, Z = (a.ravel() for a in np.meshgrid(c, c)); out = []
    for e in SUN:
        el = np.radians(e); th = np.arctan2(.39, .88) + el; d = np.array([-np.cos(th) * np.cos(el), np.sin(el), np.sin(th) * np.cos(el)], 'f4')          # as World has it
        def dark(y, w=slice(None)):
            o = np.stack([X[w], np.broadcast_to(y, X.shape)[w] if np.ndim(y) == 0 else y, Z[w]], 1).astype('f4'); return np.asarray(s.run(o, np.broadcast_to(d, o.shape).copy(), query='OCCLUDED')) >= 0
        top = np.full(len(X), LO); below = np.ones(len(X), bool)
        for y in np.arange(LO + .5, HI, 1.0): k = dark(y); top[k & below] = y; below = k          # two in a row, or it is a wire
        lo, hi = top.copy(), top + 1.0; w = np.flatnonzero(top > LO)
        for _ in range(4): m = (lo[w] + hi[w]) / 2; k = dark(m, w); lo[w[k]] = m[k]; hi[w[~k]] = m[~k]
        out.append((lo + hi) / 2 * (top > LO) + LO * (top <= LO)); print(e, 'median', np.median(out[-1]).round(1), flush=True)
    I = np.clip((np.stack(out, 1) - LO) / (HI - LO) * 255 + .5, 0, 255).astype('u1').reshape(N, N, 8); Image.fromarray(np.concatenate([I[..., :4], I[..., 4:]], 1), 'RGBA').save(B + 'shade.png')

if __name__ == '__main__': main()
