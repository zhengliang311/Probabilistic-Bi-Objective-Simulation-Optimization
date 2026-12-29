"""Toy timing for the R matrix contractions and exact frozen price iteration.
No simulator. Excludes all GP, menu, emission and scenario utility construction.
Inputs are well-conditioned. Production paths need a log-domain implementation.
"""
import os,sys,json,time
from pathlib import Path
for k in ('OMP_NUM_THREADS','NUMEXPR_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[k]='1'
import numpy as np
sys.path.insert(0,str(Path(sys.argv[1]).resolve()/'s_hetmoo_2026'))
from s_hetmoo_v7_1 import allocation_v7_1 as a
grid=a.COUNT_GRIDS[8]
layers=grid.layers
N=grid.N.astype(float)
children=[grid.CHILD[z] for z in layers[:-1]]
def solve(P,U,w):
    # Three always available actions, with three more after the first call.
    a0=np.log(P)@N.T
    mass=np.exp(a0.transpose(0,2,1))*w[:,None,:]
    m=mass.sum(2)
    b=(mass@np.concatenate((P,U),axis=-1))/m[:,:,None]
    K=b[:,:,:4].copy()
    V=b[:,:,4:].max(2)
    base=b[:,0,4:7].max(1)
    fixed=np.array([((m[:,l]*grid.multinomial[l]*V[:,l]).sum(1)-base)/i for i,l in enumerate(layers[1:],1)])
    rho=fixed.max()
    for it in range(1,51):
        W=V.copy()
        D=np.zeros_like(W)
        for l,ids in reversed(list(zip(layers[:-1],children))):
            t=K[:,l]
            R=np.einsum('ijk,ijk->ij',t,W[:,ids])
            E=1+np.einsum('ijk,ijk->ij',t,D[:,ids])
            act=(R-rho*E>V[:,l]) if l[0] else True
            W[:,l]=np.where(act,R,V[:,l])
            D[:,l]=np.where(act,E,0.)
        G=W[:,0]-base
        z=G-rho*D[:,0]
        j=z.argmax()
        if abs(z[j])<1e-11:
            assert rho>=fixed.max()-1e-12
            return dict(it=it,rate=rho,fixed=float(fixed.max()),residual=float(z[j]))
        rho=G[j]/D[j,0]
    raise ArithmeticError('price did not converge')
out=[]
for J,L in [(24,32),(24,64),(48,32)]:
    rng=np.random.default_rng(100)
    vals=[]
    for i in range(25):
        P=rng.dirichlet(np.ones(4)*20,size=(J,L))
        U=np.zeros((J,L,6))
        # Report 3 is high-risk. A failure loses 3 units. A moderately informative test.
        good=np.arange(L)<round(.625*L)
        P[:,good,:]*=[1.2,1.1,.9,.8]
        P[:,~good,:]*=[.8,.9,1.1,1.2]
        P/=P.sum(axis=2,keepdims=True)
        U[:,:,3]=np.where(good,1.,-3.)*rng.uniform(.9,1.1,size=(J,L))
        U[:,:,1:3]=-rng.uniform(.1,.2,size=(J,L,2))
        U[:,:,4:6]=U[:,:,3:4]*rng.uniform(.6,1.,size=(J,L,2))
        w=np.full((J,L),1/L)
        t=time.perf_counter()
        d=solve(P,U,w)
        d['ms']=1e3*(time.perf_counter()-t)
        vals.append(d)
    out.append(dict(J=J,L=L,N=len(N),median_ms=float(np.median([q['ms'] for q in vals])),
        max_ms=max(q['ms'] for q in vals),iterations=[q['it'] for q in vals],max_residual=max(abs(q['residual']) for q in vals)))
print(json.dumps(out,indent=2))

