"""Which line laid which piece? Builds the shapes alone, without light (about a minute), and writes them and the lines behind them to ../build/whence.
cd tools && python3 whence.py [chunk ...]; then CACHE=../build/whence python3 flicker.py says where in the source each fault is"""
import os, pickle, sys
from multiprocessing import Pool
import kit

class Laid(list):
    def __init__(self, *a): super().__init__(*a); self.by = []
    def append(self, x):
        f, s = sys._getframe(1), []
        while f and len(s) < 4:
            n = f.f_code.co_filename.rsplit('/', 1)[-1]
            if n not in ('kit.py', 'whence.py') and n.endswith('.py') and '/tools/' in f.f_code.co_filename + '/tools/': s.append(f'{n[:-3]}:{f.f_lineno}')
            f = f.f_back
        self.by.append(' '.join(s)); super().append(x)
    def pop(self, i=-1): self.by.pop(i); return super().pop(i)
    def __delitem__(self, i): del self.by[i]; super().__delitem__(i)
    def __setitem__(self, i, x):
        if isinstance(i, slice): self.by[i] = [''] * len(list(x)) if len(list(x)) != len(self[i]) else self.by[i]
        super().__setitem__(i, x)
    def __reduce__(self): return list, (list(self),)

def shape(n):
    first = kit.Mesh.__init__
    def init(self, *a, **k): first(self, *a, **k); self.P = Laid(self.P)
    kit.Mesh.__init__ = init; import town
    kept = []; slim = town.slim; town.slim = lambda m: (kept.append(m.P.by), slim(m))[1]; b = town.make(n); by = kept[-1]; pickle.dump(b, open(f'../build/whence/{n}.mesh', 'wb')); pickle.dump(by if len(by) == len(b[1].P) else [''] * len(b[1].P), open(f'../build/whence/{n}.by', 'wb')); return n, len(b[1].P), len(by)

if __name__ == '__main__':
    from town import CHUNKS
    os.makedirs('../build/whence', exist_ok=True); open('../build/whence/.gdignore', 'w').close()
    with Pool(4) as p:
        for q in p.imap_unordered(shape, sys.argv[1:] or [c for c in CHUNKS if c not in ('shore', 'meadow')], chunksize=1): print(*q)
