"""Pinned SHetKG v2 rank-update and UK bounds, deterministic algebra fixtures.
No optimizer execution, seeds or benchmark simulations. Python 3.11+.
Usage: python -B ParentCacheProbe.py PATH_TO_REPO
Single-response illustration, no refitting, BMA, search, scenario generation or timing claim.
"""
import os,sys,pathlib,json,time
for k in ('OMP_NUM_THREADS','NUMEXPR_NUM_THREADS','MKL_NUM_THREADS','OPENBLAS_NUM_THREADS'):os.environ[k]='1'
import numpy as np
from scipy.linalg import solve_triangular
from types import SimpleNamespace
sys.path.insert(0,str(pathlib.Path(sys.argv[1]).resolve()/'s_hetmoo_2026'/'s_hetmoo_v2'))
import woodbury_reml as w
def kernel(A,B,c):
    sw=np.exp(.5*c.log_phi)
    Z=A*sw
    W=B*sw
    s=np.maximum((Z**2).sum(1)[:,None]+(W**2).sum(1)[None]-2*Z@W.T,0)
    t=np.sqrt(5*s)
    return np.exp(c.log_sf2)*(1+t+5*s/3)*np.exp(-t)+np.exp(c.log_slin2)*(A-c.z_center)@(B-c.z_center).T/A.shape[1]
def cache(inverse,y,n,eta,H):
    a=inverse.sum(1)
    d=a.sum()
    P=inverse-np.outer(a,a)/d
    y0=(a@y)/d
    lam=np.exp(eta)/n
    H_eta=.5*np.outer(lam,lam)*(P*P)
    H_eta[np.diag_indices(len(n))]+=.5*(n-1)
    R=H.T@H_eta@H+np.diag([.001]+[.08]*(H.shape[1]-1))
    return a,d,P,P@y,y0,np.linalg.inv(R)
def compare(C,B):
    return float(np.max(abs(C-B)))
def med(fn):
    ts=[]
    fn()
    for _ in range(5):
        start=time.perf_counter()
        fn()
        ts.append((time.perf_counter()-start)*1e3)
    return float(np.median(ts))
def check(m):
    k,q,d=64,1600,24
    # Fixed lattice fixture. Values are bounded test vectors with no random draws.
    j=np.arange(d)
    i=np.arange(m+q+1)[:,None]
    X=np.floor(11*np.mod((i+1)*np.sqrt(np.array([2,3,5,7,11,13,17,19,23,29,31,37,41,43,47,53,59,61,67,71,73,79,83,89])),1.))/10
    assert len(np.unique(X,axis=0))==len(X)
    U,ext,queries=X[:m],X[m:m+1],X[m+1:]
    phi=.05+.2*np.cos(j/3)**2
    n=1.+(np.arange(m)%7==0)
    y=np.sin(np.arange(m)*.42)
    sse=.1*(n-1)
    c=SimpleNamespace(basis_type='box',y_shift=0.,y_scale=1.,z_center=np.full(d,.5),dim=d,
         log_sf2=0.,log_slin2=-1.,log_phi=np.log(phi),psi_mean=np.zeros(d+1),psi_std=np.ones(d+1),sel_var_cols=[0,1],
         beta_eta=np.array([-2.,.1,-.3]),c_kappa=1.,jitter=1.e-6,ell_reml_hom=0.,eta_bounds=(-6.,1.))
    model=w.recondition_woodbury_reml_model(c,U,n,y,sse)
    Q=model.L_inv.T@model.L_inv
    K=kernel(queries,U,c)
    H=np.c_[np.ones(m),U[:,:2]-.5]
    lam=np.exp(H@c.beta_eta)/n
    a,d1,P,z,beta,cov=cache(Q,y,n,H@c.beta_eta,H)
    diag0=np.exp(c.log_sf2)+np.exp(c.log_slin2)*np.sum((queries-c.z_center)**2,1)/d+(1-K@a)**2/d1
    def oracle(): return diag0-((K@model.L_inv.T)**2).sum(1)
    def screen(): return diag0-((K[:,:k]@model.L_inv[:k,:k].T)**2).sum(1)
    vv=oracle()
    assert (vv<=screen()+1e-12).all()
    err=compare(vv,model.predict_mean(queries)[1])
    m1,v1=model.predict_mean(U)
    D=lam+c.jitter
    exact_mean=y-D*z
    exact_var=D-D**2*np.diag(P)
    err=max(err,compare(m1,exact_mean),compare(v1,exact_var))
    shortcut_mean,shortcut_var,_=model.train_posteriors_and_lodo()
    # Check both updates including Fisher and UK mean, keeping hyperparameters fixed.
    nc=n.copy(); idx=3; nc[idx]+=1
    yc=y.copy(); yc[idx]=.7
    delta=lam[idx]*(n[idx]/nc[idx]-1)
    def rep():
        Qi=Q-(delta/(1+delta*Q[idx,idx]))*np.outer(Q[:,idx],Q[idx])
        return cache(Qi,yc,nc,H@c.beta_eta,H)
    def slowrep():return w.recondition_woodbury_reml_model(c,U,nc,yc,sse)
    Hx=np.vstack([H,np.r_[1.,ext[0,:2]-.5]])
    nx=np.append(n,1.);yx=np.append(y,.2)
    def add():
        u=kernel(U,ext,c)[:,0]
        r=Q@u
        schur=kernel(ext,ext,c)[0,0]+np.exp(Hx[-1]@c.beta_eta)+c.jitter-u@r
        qnew=np.empty((m+1,m+1))
        qnew[:m,:m]=Q+np.outer(r,r)/schur
        qnew[-1,:m]=qnew[:m,-1]=-r/schur
        qnew[-1,-1]=1/schur
        return cache(qnew,yx,nx,Hx@c.beta_eta,Hx)
    def slowadd():return w.recondition_woodbury_reml_model(c,X[:m+1],nx,yx,np.append(sse,0.))
    for fast,slow in [(rep,slowrep),(add,slowadd)]:
        a,d1,P,z,beta,cov=fast();z1=slow()
        err=max(err,compare(z,z1.Py),compare(np.diag(P),z1.P_diag),compare(cov,z1.cov_beta_eta),abs(beta-z1.beta0),compare(a,z1.C_inv_1))
    assert err<1e-9
    return dict(m=m,Q=q,r=k,max_absolute_error=float(err),train_difference_legacy_mean=compare(m1,shortcut_mean),train_difference_legacy_variance=compare(v1,shortcut_var),
      median_ms={name:med(f) for name,f in [('base_rep',slowrep),('cache_rep',rep),('base_add',slowadd),('cache_add',add),('cached_K_exact_variance',oracle),('cached_K_bound',screen),('query_mean_variance',lambda:model.predict_mean(queries))]})
if __name__=='__main__': print(json.dumps([check(m) for m in [96,384,720]],indent=2))
