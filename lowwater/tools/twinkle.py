"""Finds what would shimmer in a headset: the same view shot with the head turned by a third of a pixel, three times over.
make VIEWS.json OUT.json [names...]   writes the jittered views
rate DIR OUT.jpg names...             marks pixels that jump, and prints how many in each view"""
import os, sys, json
import numpy as np
if sys.argv[1] == 'make':
    d = json.load(open(sys.argv[2])); out = {}
    for k in sys.argv[4:] or d:
        v = d[k]; e, l = np.array(v['eye'], float), np.array(v['look'], float); f = l - e; r = np.cross(f, [0, 1, 0]); r /= np.linalg.norm(r); u = np.cross(r, f / np.linalg.norm(f))
        px = 2 * np.tan(np.radians(v.get('fov', 75) / 2)) / float(os.environ.get('H', 560)) * np.linalg.norm(f)
        for i, (a, b) in enumerate(((0, 0), (.35, .2), (-.2, .4))): out[f'{k}_{i}'] = dict(v, look=(l + r * a * px + u * b * px).tolist())
    json.dump(out, open(sys.argv[3], 'w'))
else:
    from PIL import Image
    tiles = []
    for k in sys.argv[4:]:
        A = np.stack([np.asarray(Image.open(f'{sys.argv[2]}/{k}_{i}.png').convert('RGB'), float).max(2) for i in range(3)]); jump = A.max(0) - A.min(0); m = np.median(A, 0)
        g = np.maximum.reduce([np.abs(np.roll(m, s, a) - m) for s in (-1, 1) for a in (0, 1)])          # an edge moving by a third of a pixel explains this much
        bad = jump > g * .8 + 40; print(f'{k:12s} {bad.mean() * 1e4:6.1f} per 10,000'); im = np.repeat((m * .35)[..., None], 3, 2); fat = bad.copy()
        for s in (-1, 1):
            for a in (0, 1): fat |= np.roll(bad, s, a)
        im[fat] = (255, 80, 40); tiles.append(im.astype(np.uint8))
    n = int(np.ceil(len(tiles) / 3)); h, w = tiles[0].shape[:2]; tiles += [tiles[0] * 0] * (n * 3 - len(tiles)); Image.fromarray(np.concatenate([np.concatenate(tiles[i * 3:i * 3 + 3], 1) for i in range(n)])).resize((w * 2, h * 2 * n // 3)).save(sys.argv[3])
