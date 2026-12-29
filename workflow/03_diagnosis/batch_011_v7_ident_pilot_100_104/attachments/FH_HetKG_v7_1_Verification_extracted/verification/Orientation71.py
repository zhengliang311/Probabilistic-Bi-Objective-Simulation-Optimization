"""Sign ambiguity of the 12-node joint rule at immutable covariance. No simulation."""
import sys,os,json
from pathlib import Path
from unittest.mock import patch
for k in ('OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS'):os.environ[k]='1'
import numpy as np
from scipy.special import ndtri,ndtri_exp
sys.path.insert(0,str(Path(sys.argv[1]).resolve()/'s_hetmoo_2026'))
from s_hetmoo_v7 import allocation_v7 as a, surrogate_v7 as gp, runner_v7 as r
assert r.V7_SOURCE_SHA256=='c0e70d375c0982547eda0fdea763ecd69e71559757ef7209bd9b586dca563d51'
f=np.array([[.2,.35]])
v=np.array([[0.,.01]])
noise=v.copy()
V=np.diag([.05,.3,.05,.04])[None]
mu,h,lam,za=np.array([-2.]),np.zeros(1),.35,ndtri(.05)
lp,lq=gp._admission(mu,h,V,(0.,0.),0.,za,lam)
aux=np.array([[-2.,0.,0.,0.,lam,0.,za,0.,1.,lp[0],lq[0],0.]])
data=(f,v,noise,np.exp(lp),-ndtri_exp(lq),V,aux)
orig=np.linalg.eigh
def show(sign):
    def alter(c):
        values,U=orig(c)
        U=U*sign
        assert np.allclose((U*values[...,None,:])@U.swapaxes(-1,-2),c,atol=1e-14,rtol=0)
        return values,U
    with patch.object(np.linalg,'eigh',alter):
        T=a.build_tables(8,8,data,data,[],allow_replication=False)
    return dict(sign=sign.tolist(),pi0=float(T.pi[0,0]),p_event=float(T.P[0,0,0]),
                kind=T.partitions[0].kind,G1=float(T.G[0,1]),G8=float(T.G[0,8]))
out=[show(np.array(s)) for s in [(1,1,1),(-1,1,1),(1,-1,1),(1,1,-1)]]
assert np.ptp([x['pi0'] for x in out])<1e-13 and np.ptp([x['p_event'] for x in out])>1e-6
print(json.dumps(out,indent=2))
