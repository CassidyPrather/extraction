"""What in the town is bare colour, with no stuff to it at all? Lists the largest by the line that laid them, nearest to where you walk first.
cd tools && python3 whence.py && python3 bare.py [how many]"""
import pickle, sys, os, linecache, numpy as np
from collections import defaultdict
from town import CHUNKS
S = defaultdict(lambda: [0, 0, None, None, set()])
for c in CHUNKS:
    try: m, by = pickle.load(open(f'../build/whence/{c}.mesh', 'rb'))[1], pickle.load(open(f'../build/whence/{c}.by', 'rb'))
    except FileNotFoundError: continue
    for i, (p, k, q) in enumerate(zip(m.P, m.K, by)):
        if not len(p) or k[0] != 0: continue
        f = np.linalg.norm(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]), axis=1) / 2; big = float(f.sum()); s = S[' '.join(q.split(' ')[:2])]; s[0] += big; s[1] += 1; s[4].add(c)
        if s[2] is None or big > s[2]: s[2] = big; s[3] = p.reshape(-1, 3).mean(0).round(2), (np.ptp(p.reshape(-1, 3), 0)).round(2), np.asarray(m.C[i]).reshape(-1, 3).mean(0).round(2)
for q, (a, n, b, w, cs) in sorted(S.items(), key=lambda r: -r[1][0] / r[1][1] ** .5)[:int(sys.argv[1]) if len(sys.argv) > 1 else 60]:
    f, l = q.split(' ')[0].split(':') if ':' in q else ('?', 0); print(f'{a:7.2f} m2 {n:5d} x, largest {b:.2f} at {w[0]} size {w[1]} colour {w[2]} {",".join(sorted(cs))}  {q}\n        {linecache.getline(f + ".py", int(l)).strip()[:170]}')
