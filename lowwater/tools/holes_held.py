"""Like holes.py, for what the hands hold and the Heron is made of: looks at each thing from all round for the undrawn back of something."""
import sys
import numpy as np, things
from things import *
from embreex import rtcore_scene as rs
from embreex.mesh_construction import TriangleMesh
from scipy.spatial import cKDTree
rng=np.random.default_rng(1)
for n in (sys.argv[1:] or things.PARTS):
    m=Mesh()
    try: things.PARTS[n](m)
    except Exception as e: print(n,'ERR',e); continue
    P,N=m.soup()[:2]; g=np.cross(P[:,1]-P[:,0],P[:,2]-P[:,0]); a=np.linalg.norm(g,axis=1); k=a>1e-12; P,N,g,a=P[k],N[k],g[k],a[k]
    g*=np.sign((g*N.mean(1)).sum(1))[:,None]; u=g/a[:,None]
    lo,hi=P.min((0,1)),P.max((0,1)); c=(lo+hi)/2; r=np.linalg.norm(hi-lo)/2
    s=rs.EmbreeScene(); TriangleMesh(s,P.astype('f4'))
    d=rng.normal(size=(60000,3)); d/=np.linalg.norm(d,axis=1)[:,None]; o=c+d*r*2.5; t=c+(rng.random((60000,3))-.5)*(hi-lo); w=t-o; w/=np.linalg.norm(w,axis=1)[:,None]
    R=s.run(o.astype('f4'),w.astype('f4'),output=1); h,f=R['primID'],R['tfar']; q=h>=0; b=np.flatnonzero(q); b=b[(u[h[b]]*w[b]).sum(1)>.12]
    V=P.reshape(-1,3); T=cKDTree(V); vn=np.repeat(u,3,0); bad=[]
    for i in b:
        p=o[i]+w[i]*f[i]; tri=h[i]; j=np.array(T.query_ball_point(P[tri].mean(0),np.linalg.norm(P[tri]-P[tri].mean(0),axis=1).max()+.004),int); e=np.abs((V[j]-p)@u[tri])
        if ((e<.004)&(vn[j]@u[tri]<-.6)).sum()<3: bad.append(p)
    if len(bad)>.0008*q.sum():
        bad=np.array(bad); med=bad[np.argmin(np.linalg.norm(bad-np.median(bad,0),axis=1))]
        print(f'{n:14s} {100*len(bad)/q.sum():6.2f}% of looks, size {2*r:.2f}, mostly near {med.round(3)} box {lo.round(2)} {hi.round(2)}')
print(len(things.PARTS),'things')
